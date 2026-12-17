// Progressive enhancement only. The Markdown pages work without JavaScript.
'use strict';

function node(tag, text) {
  const element = document.createElement(tag);
  element.textContent = text;
  return element;
}

function copyButton(source, label) {
  const button = node('button', label);
  button.type = 'button';
  let timer;
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(source.textContent.trim());
      button.textContent = 'Copied';
    } catch {
      window.getSelection().selectAllChildren(source);
      button.textContent = 'Selected · copy manually';
    }
    clearTimeout(timer);
    timer = setTimeout(() => { button.textContent = label; }, 2400);
  });
  return button;
}

function planner(section) {
  const tools = {
    generic: 'Any file-aware agent', codex: 'Codex', claude: 'Claude Code',
    copilot: 'GitHub Copilot', gemini: 'Gemini CLI', cursor: 'Cursor',
    hermes: 'Hermes Agent', flat: 'Chat prompt'
  };
  const select = document.createElement('select');
  for (const [key, label] of Object.entries(tools)) select.add(new Option(label, key));
  const tool = node('label', 'Agent tool');
  tool.append(select);
  const create = document.createElement('input');
  create.type = 'checkbox';
  create.checked = true;
  const fresh = node('label', 'Create a new folder');
  fresh.prepend(create);
  const command = document.createElement('code');
  const pre = document.createElement('pre');
  pre.append(command);
  const info = document.createElement('span');
  info.setAttribute('role', 'status');
  function update() {
    command.textContent = 'python3 tools/wizard/wizard.py install --target ~/my-project' +
      (create.checked ? ' --create' : '') + ' --harness ' + select.value + ' --dry-run';
    const hints = {
      claude: 'Follow the plugin steps printed by the installer.',
      hermes: 'Review the project before trusting its skills.',
      flat: 'Check the exported prompt before sharing it with a chat tool.',
      copilot: 'Review the agent profiles under .github/agents/.'
    };
    info.textContent = (hints[select.value] || 'Review the generated instructions and host permissions.') +
      ' Remove --dry-run only after reviewing the preview.';
  }
  select.addEventListener('change', update);
  create.addEventListener('change', update);
  update();
  section.className = 'setup';
  section.append(node('h2', 'Preview an install'), node('p', 'Run from the clone. Replace ~/my-project with your own folder.'),
    tool, fresh, pre, copyButton(command, 'Copy preview command'), info);
  section.hidden = false;
}

document.querySelectorAll('.language-bash pre, pre.language-bash, pre:has(> code.language-bash)').forEach(pre => {
  if (pre.textContent.trim().includes('\n')) return;
  const button = copyButton(pre, 'Copy command');
  button.className = 'copy-code';
  pre.after(button);
});
const setup = document.getElementById('setup-planner');
if (setup) planner(setup);
