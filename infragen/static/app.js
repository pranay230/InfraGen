const $ = (selector) => document.querySelector(selector);
const modal = $('#modal');
let projects = [];
let currentProject = null;
let currentFile = null;

function toast(message) {
  const element = $('#toast');
  element.textContent = message;
  element.classList.add('show');
  setTimeout(() => element.classList.remove('show'), 2600);
}

function openModal() {
  modal.classList.remove('hidden');
  setTimeout(() => $('#project-name').focus(), 30);
}

function closeModal() {
  modal.classList.add('hidden');
  $('#form-error').textContent = '';
  $('#project-form').reset();
}

async function request(path, options = {}) {
  const response = await fetch(path, {headers: {'Content-Type': 'application/json'}, ...options});
  const data = response.headers.get('content-type')?.includes('json') ? await response.json() : null;
  if (!response.ok) throw new Error(data?.error || 'Something went wrong. Please try again.');
  return data;
}

function renderProjects() {
  $('#stat-projects').textContent = projects.length;
  $('#project-count').textContent = projects.length;
  const list = $('#projects');
  const empty = $('#empty-state');
  empty.classList.toggle('hidden', projects.length > 0);
  list.innerHTML = projects.slice(0, 4).map((project) => {
    const date = new Date(project.updated_at).toLocaleDateString(undefined, {month: 'short', day: 'numeric'});
    const state = project.status.replaceAll('_', ' ');
    return `<article class="project-card"><div class="project-symbol">◇</div><div class="project-info"><b>${escapeHtml(project.name)}</b><p>${escapeHtml(project.description || 'AWS infrastructure project')}</p><div class="project-meta"><span class="status">${escapeHtml(state)}</span><span>${escapeHtml(project.provider)}</span><span>Updated ${date}</span></div></div><button class="project-open" title="Open project" data-open="${project.id}">↗</button></article>`;
  }).join('');
  list.querySelectorAll('[data-open]').forEach((button) => button.addEventListener('click', () => openProject(button.dataset.open)));
  const done = projects.some((project) => project.status === 'validated');
  $('#stat-validation').textContent = done ? String(projects.filter((project) => project.status === 'validated').length) : '—';
}

function escapeHtml(text) {
  return String(text).replace(/[&<>"']/g, (character) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[character]));
}

async function refresh() {
  try { projects = await request('/api/projects'); renderProjects(); }
  catch (error) { toast(`Could not load projects: ${error.message}`); }
}

async function openProject(id) {
  try {
    const project = await request(`/api/projects/${id}`);
    currentProject = project;
    $('#workbench-title').textContent = project.name;
    $('#requirements').value = project.requirements || project.description || '';
    $('#workbench-message').textContent = '';
    $('#validation-result').innerHTML = '';
    $('#workbench').classList.remove('hidden');
    renderArchitecture(project.architecture);
    renderFiles(project.files);
  } catch (error) { toast(error.message); }
}

function renderArchitecture(architecture) {
  const root = $('#architecture-view');
  if (!architecture) {
    root.innerHTML = '<div class="workbench-empty"><span>✳</span><b>Your architecture proposal will appear here.</b><small>Describe your requirements, then generate a plan to review components, dependencies, security and risks.</small></div>';
    $('#generate-button').disabled = true;
    return;
  }
  const positions = architecture.components.map((item, index) => ({...item, x: 70 + (index % 3) * 280, y: 28 + Math.floor(index / 3) * 135}));
  const byId = Object.fromEntries(positions.map((item) => [item.id, item]));
  const paths = architecture.dependencies.map((edge) => {
    const from = byId[edge.from], to = byId[edge.to];
    if (!from || !to) return '';
    return `<path d="M ${from.x + 115} ${from.y + 43} C ${from.x + 165} ${from.y + 43}, ${to.x + 65} ${to.y + 43}, ${to.x + 115} ${to.y + 43}"/>`;
  }).join('');
  root.innerHTML = `<div class="architecture-summary"><h3>${escapeHtml(architecture.summary)}</h3><p>${escapeHtml(architecture.provider)} · ${escapeHtml(architecture.region)} · ${architecture.availability_zones} availability zones · ${architecture.components.length} components</p></div><div class="diagram-wrap"><svg class="dependency-lines" viewBox="0 0 920 ${Math.max(180, Math.ceil(positions.length / 3) * 135)}" aria-label="Architecture dependencies">${paths}</svg>${positions.map((item) => `<article class="diagram-node" style="left:${item.x}px;top:${item.y}px" title="${escapeHtml(item.reason)}"><small>${escapeHtml(item.kind)}</small><b>${escapeHtml(item.name)}</b><span>${escapeHtml(item.description)}</span></article>`).join('')}</div><div class="architecture-grid">${architecture.components.map((item) => `<article class="component-card"><h4>${escapeHtml(item.name)}</h4><p>${escapeHtml(item.description)}</p><small>Why: ${escapeHtml(item.reason)}</small><small class="risk">Risk: ${escapeHtml(item.risk)}</small></article>`).join('')}</div><div class="architecture-security"><b>Security recommendations</b><ul>${architecture.security.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul></div><div class="architecture-security"><b>Architecture risks</b><ul>${architecture.risks.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul></div><p class="workbench-message">Cost estimate: ${escapeHtml(architecture.estimated_monthly_cost.label)} — ${escapeHtml(architecture.estimated_monthly_cost.note)}</p>`;
  $('#generate-button').disabled = false;
}

function renderFiles(files) {
  const names = files ? Object.keys(files).sort() : [];
  $('#code-area').classList.toggle('hidden', names.length === 0);
  $('#download-project').disabled = names.length === 0;
  $('#validate-button').disabled = names.length === 0;
  if (!names.length) return;
  currentProject.files = files;
  $('#file-list').innerHTML = names.map((name) => `<button class="file-button ${name === currentFile ? 'active' : ''}" data-file="${escapeHtml(name)}">${escapeHtml(name)}</button>`).join('');
  if (!currentFile || !files[currentFile]) currentFile = names[0];
  selectFile(currentFile);
  $('#file-list').querySelectorAll('[data-file]').forEach((button) => button.addEventListener('click', () => selectFile(button.dataset.file)));
}

function selectFile(name) {
  currentFile = name;
  $('#file-name').textContent = name;
  $('#code-editor').value = currentProject.files[name];
  $('#file-list').querySelectorAll('[data-file]').forEach((button) => button.classList.toggle('active', button.dataset.file === name));
}

$('#workbench-close').addEventListener('click', () => $('#workbench').classList.add('hidden'));
$('#workbench').addEventListener('click', (event) => { if (event.target === $('#workbench')) $('#workbench').classList.add('hidden'); });
$('#plan-button').addEventListener('click', async () => {
  if (!currentProject) return;
  const requirements = $('#requirements').value.trim();
  if (!requirements) { $('#workbench-message').textContent = 'Describe the infrastructure first.'; return; }
  $('#plan-button').disabled = true;
  $('#workbench-message').textContent = 'Planning architecture…';
  try {
    currentProject = await request(`/api/projects/${currentProject.id}/plan`, {method: 'POST', body: JSON.stringify({requirements})});
    renderArchitecture(currentProject.architecture);
    renderFiles(currentProject.files);
    $('#workbench-message').textContent = 'Proposal ready to review.';
    await refresh();
  } catch (error) { $('#workbench-message').textContent = error.message; }
  finally { $('#plan-button').disabled = false; }
});

$('#generate-button').addEventListener('click', async () => {
  if (!currentProject) return;
  $('#generate-button').disabled = true;
  $('#workbench-message').textContent = 'Generating modular Terraform…';
  try {
    currentProject = await request(`/api/projects/${currentProject.id}/generate`, {method: 'POST', body: JSON.stringify({environment: 'production'})});
    renderArchitecture(currentProject.architecture);
    renderFiles(currentProject.files);
    $('#workbench-message').textContent = `${Object.keys(currentProject.files).length} files generated. Review and edit before use.`;
    await refresh();
  } catch (error) { $('#workbench-message').textContent = error.message; }
  finally { $('#generate-button').disabled = !currentProject.architecture; }
});

$('#save-file').addEventListener('click', async () => {
  if (!currentProject) return;
  currentProject.files[currentFile] = $('#code-editor').value;
  $('#save-state').textContent = 'Saving…';
  try {
    currentProject = await request(`/api/projects/${currentProject.id}/files`, {method: 'PUT', body: JSON.stringify({files: currentProject.files})});
    renderFiles(currentProject.files);
    $('#save-state').textContent = 'Saved';
    $('#validation-result').innerHTML = '';
  } catch (error) { $('#save-state').textContent = error.message; }
});

$('#validate-button').addEventListener('click', async () => {
  if (!currentProject) return;
  const files = {...currentProject.files, [currentFile]: $('#code-editor').value};
  $('#validation-result').textContent = 'Validating project…';
  try {
    const result = await request(`/api/projects/${currentProject.id}/files`, {method: 'PUT', body: JSON.stringify({files})});
    currentProject = await request(`/api/projects/${currentProject.id}/validate`, {method: 'POST', body: '{}'});
    const validation = currentProject.result;
    currentProject = currentProject.project;
    $('#validation-result').innerHTML = `<b class="${validation.valid ? 'pass' : 'fail'}">${validation.valid ? '✓ Checks passed' : '⚠ Validation found issues'}</b><div>${escapeHtml(validation.validator)} · ${escapeHtml(validation.note)}</div>${validation.issues.length ? `<ul>${validation.issues.map((issue) => `<li>${escapeHtml(issue.file)}: ${escapeHtml(issue.message)}</li>`).join('')}</ul>` : ''}`;
    await refresh();
  } catch (error) { $('#validation-result').textContent = error.message; }
});

$('#download-project').addEventListener('click', () => {
  if (currentProject) window.location.href = `/api/projects/${currentProject.id}/download`;
});

$('#revisions-button').addEventListener('click', async () => {
  if (!currentProject) return;
  try {
    const revisions = await request(`/api/projects/${currentProject.id}/revisions`);
    if (!revisions.length) return toast('No generated artifact revisions yet.');
    const selected = revisions[0];
    const detail = await request(`/api/projects/${currentProject.id}/revisions/${selected.revision}`);
    const changed = Object.keys(detail.changes);
    alert(`Artifact revision ${selected.revision}\nSHA-256 ${selected.digest}\nCreated ${new Date(selected.created_at).toLocaleString()}\n\n${changed.length} changed files:\n${changed.join('\n') || 'No changed files'}`);
  } catch (error) { toast(error.message); }
});

$('#new-project').addEventListener('click', openModal);
$('#empty-create').addEventListener('click', openModal);
$('#cancel-create').addEventListener('click', closeModal);
$('#modal-close').addEventListener('click', closeModal);
modal.addEventListener('click', (event) => { if (event.target === modal) closeModal(); });
document.addEventListener('keydown', (event) => { if (event.key === 'Escape') closeModal(); });
$('#all-projects').addEventListener('click', () => $('#projects').scrollIntoView({behavior: 'smooth', block: 'center'}));
$('#project-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = event.submitter;
  button.disabled = true;
  try {
    const form = new FormData(event.currentTarget);
    const project = await request('/api/projects', {method: 'POST', body: JSON.stringify({name: form.get('name'), description: form.get('description')})});
    closeModal();
    await refresh();
    toast('Project created. Your workspace is ready.');
    openProject(project.id);
  } catch (error) { $('#form-error').textContent = error.message; }
  finally { button.disabled = false; }
});

refresh();
