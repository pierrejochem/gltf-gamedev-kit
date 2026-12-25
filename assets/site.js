// Copy buttons for every command and prompt block.
for (const block of document.querySelectorAll('pre.cmd')) {
  const holder = document.createElement('div'); holder.className = 'holder';
  block.replaceWith(holder); holder.append(block);
  const button = document.createElement('button');
  button.type = 'button'; button.className = 'copy-btn'; button.textContent = 'Copy';
  button.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(block.textContent.trim()); button.textContent = 'Copied'; button.classList.add('done'); }
    catch { button.textContent = 'Select and copy'; }
    setTimeout(() => { button.textContent = 'Copy'; button.classList.remove('done'); }, 1800);
  });
  holder.append(button);
}
// The model viewer loads only when asked: it pulls in a 3D engine, and on a phone an
// embedded 3D view would otherwise capture scrolling.
const start = document.querySelector('[data-start-viewer]');
if (start) start.addEventListener('click', () => {
  const stage = start.closest('.stage');
  const frame = document.createElement('iframe');
  frame.src = 'viewer/'; frame.title = 'Model viewer'; frame.allow = 'fullscreen';
  stage.replaceChildren(frame);
  frame.focus();
});
