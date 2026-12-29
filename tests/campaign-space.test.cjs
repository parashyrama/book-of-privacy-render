const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.join(__dirname, '..');
const reader = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const html = fs.readFileSync(path.join(root, 'campaign.html'), 'utf8').replace(/\r\n/g, '\n');
const post = html.match(/<p id="campaign-post" lang="bn">([\s\S]*?)<\/p>/)[1];
const script = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)]
  .map(match => match[1])
  .find(source => source.includes("getElementById('copy-campaign-post')"));

test('the only Campaign link is in the collapsed masthead menu', () => {
  const header = reader.match(/<header[\s\S]*?<\/header>/)[0];
  assert.match(header, /<button id="menu-toggle"[^>]*aria-expanded="false" aria-controls="menu-links">/);
  assert.match(header, /<div id="menu-links" hidden><a href="campaign\.html">Campaign<\/a>/);
  assert.equal(reader.match(/href="campaign\.html"/g).length, 1);
  assert.doesNotMatch(reader, /#campaign-space|campaign-post|Moonlit%20/);
  assert.match(html, /id="back" href="index.html"/);
  assert.match(html, /getElementById\('back'\).href = '\.\/'/);
  assert.ok(JSON.parse(fs.readFileSync(path.join(root, 'payment-client.json'), 'utf8')).assets.includes('campaign.html'));
});

const images = [...html.matchAll(/<img src="([^"]+)"/g)].map(match => match[1]);

test('the gallery covers every public PNG once and the service lists each original', () => {
  const files = fs.readdirSync(path.join(root, 'Gallary'))
    .filter(name => /\.png$/i.test(name)).map(name => 'Gallary/' + name);
  assert.deepEqual(images.map(decodeURIComponent).sort(), [...files].sort());
  assert.equal(new Set(images).size, files.length);
  const client = JSON.parse(fs.readFileSync(path.join(root, 'payment-client.json'), 'utf8'));
  for (const file of files) {
    assert.ok(fs.statSync(path.join(root, file)).size > 0);
    assert.ok(client.assets.includes(file));
  }
  assert.equal(html.match(/<button type="button" aria-haspopup="dialog">/g).length, files.length);
  assert.match(html, /dialog img \{[^}]*object-fit: contain/);
});

test('each tile opens its original, arrows and buttons cycle, and Close dismisses', () => {
  const source = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)]
    .map(match => match[1]).find(code => code.includes('function showPoster'));
  for (const base of ['file:///book/', 'http://127.0.0.1:8787/']) {
    const panels = images.map(src => {
      const controls = { button: {}, img: { src: new URL(src, base).href, alt: src } };
      return { querySelector: key => controls[key] };
    });
    const controls = {};
    const dialog = {
      querySelector: key => controls[key] ||= {},
      addEventListener(key, fn) { this[key] = fn; },
      showModal() { this.open = true; },
      close() { this.open = false; }
    };
    vm.runInNewContext(source, { document: {
      getElementById: () => dialog, querySelectorAll: () => panels
    } });
    const verify = i => {
      assert.equal(dialog.open, true);
      assert.equal(controls.img.src, new URL(images[i], base).href);
      assert.equal(controls.a.href, controls.img.src);
      assert.equal(controls.a.download, path.basename(decodeURIComponent(images[i])));
    };
    panels.forEach((panel, i) => {
      panel.querySelector('button').onclick();
      verify(i);
      controls['[data-i18n="close"]'].onclick();
      assert.equal(dialog.open, false);
    });
    panels[0].querySelector('button').onclick();
    controls['[data-i18n="previous"]'].onclick();
    verify(images.length - 1);
    controls['[data-i18n="next"]'].onclick();
    verify(0);
    dialog.keydown({ key: 'ArrowRight' });
    verify(1);
    dialog.keydown({ key: 'ArrowLeft' });
    verify(0);
  }
});

async function clickCopy({ clipboard, execCommand }) {
  let click;
  let selected;
  const status = {};
  const elements = {
    'copy-campaign-post': { addEventListener: (_, listener) => { click = listener; } },
    'campaign-post': { textContent: post },
    'campaign-status': status
  };
  const selection = {
    removeAllRanges() { selected = undefined; },
    addRange(range) { selected = range.node; }
  };
  vm.runInNewContext(script, {
    document: {
      documentElement: { lang: 'en' },
      getElementById: id => elements[id],
      createRange: () => ({ selectNodeContents(node) { this.node = node; } }),
      execCommand
    },
    navigator: { clipboard },
    window: { getSelection: () => selection }
  });
  await click();
  return { message: status.textContent, selected };
}

test('Copy post writes the visible Bengali text with its paragraph breaks', async () => {
  let copied;
  const { message } = await clickCopy({ clipboard: { writeText(text) { copied = text; } } });
  assert.equal(copied, post);
  assert.ok(copied.includes('পাঠচক্রের সংগঠক হোন।') && copied.includes('\n\n'));
  assert.equal(message, 'Post copied.');
});

test('blocked clipboard leaves the post selected for manual copying', async () => {
  const { message, selected } = await clickCopy({ execCommand: () => false });
  assert.equal(selected.textContent, post);
  assert.match(message, /Post selected/);
});

test('Gallery follows Copy post and keeps thumbnails bounded as the grid grows', () => {
  assert.ok(html.indexOf('id="copy-campaign-post"') < html.indexOf('id="gallery"'));
  assert.match(html, /<h2 id="gallery"[^>]*>Gallery<\/h2>/);
  assert.match(html, /grid-template-columns: repeat\(auto-fill,/);
  assert.match(html, /\.posters figure \{[^}]*max-width: 11rem/);
  assert.match(html, /\.posters img \{[^}]*height: 9rem; object-fit: contain/);
});

test('hamburger toggles the link, dismisses outside and restores focus on Escape', () => {
  const source = [...reader.matchAll(/<script>([\s\S]*?)<\/script>/g)]
    .map(match => match[1]).find(code => code.includes("getElementById('menu-toggle')"));
  const events = {};
  const links = { hidden: true };
  const button = {
    addEventListener(name, fn) { events.activate = fn; },
    setAttribute(name, value) { this[name] = value; },
    focus() { this.focused = true; },
    contains(target) { return target === this; }
  };
  vm.runInNewContext(source, { document: {
    getElementById: id => id === 'menu-toggle' ? button : links,
    addEventListener(name, fn) { events[name] = fn; }
  } });
  events.activate();
  events.click({ target: button });
  assert.equal(links.hidden, false);
  assert.equal(button['aria-expanded'], 'true');
  events.keydown({ key: 'Escape' });
  assert.equal(button.focused, true);
  assert.equal(links.hidden, true);
  assert.equal(button['aria-expanded'], 'false');
  events.activate();
  events.click({ target: {} });
  assert.equal(links.hidden, true);
});
