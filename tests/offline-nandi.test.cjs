const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync('index.html', 'utf8');

test('the bilingual password notice precedes separate help and protected chapter 8', () => {
  const manuscript = fs.readFileSync('private-communication-digital-asset-security.md', 'utf8').replaceAll('\r\n', '\n');
  const positions = ['basicswap-use', 'offline-nandi', 'telegram-help', 'nandi']
    .map(id => html.indexOf('id="' + id + '"'));
  assert.ok(positions.every((pos, i) => pos > (positions[i - 1] ?? -1)));
  const title = 'Grab Your Password';
  const sentence = 'Only after you’ve paid, contact me on Telegram to request the password for the next chapter.';
  const notice = html.slice(positions[1], positions[2]).split('</section>')[0];
  assert.equal(notice.slice(notice.indexOf('>') + 1).replace(/<[^>]+>/g, '').trim().replace(/\s+/g, ' '), title + ' ' + sentence);
  assert.ok(html.includes('href="#offline-nandi" data-i18n="offline0">' + title));
  assert.ok(html.includes('offline0: "আপনার পাসওয়ার্ড নিন"'));
  assert.ok(html.includes('offline1: "কেবল পেমেন্ট করার পরই পরবর্তী অধ্যায়ের পাসওয়ার্ড চাইতে টেলিগ্রামে আমার সঙ্গে যোগাযোগ করুন।"'));
  assert.ok(manuscript.includes('## ' + title + '\n\n' + sentence + '\n\n## Chapter 8'));
  for (const [, key] of html.matchAll(/data-i18n="((?:offline|navOffline|help)\w*)"/g)) {
    assert.match(html, new RegExp(key + ': "[^"]*[অ-৿]'));
  }
  for (const [, script] of html.matchAll(/<script>([\s\S]*?)<\/script>/g)) new vm.Script(script);
});

test('help needs no payment API and stays inactive without a Telegram URL', () => {
  const setup = html.slice(html.indexOf('const telegramPrivateUrl'), html.indexOf('const englishText'));
  for (const url of ['', 'https://t.me.example/invalid', 'https://t.me/m/test_only']) {
    const link = {};
    const action = { hidden: true, querySelector: () => link };
    const pending = { hidden: false };
    const document = { getElementById: id => id === 'telegram-action' ? action : pending };
    vm.runInNewContext(setup.replace(/const telegramPrivateUrl = .*?;/, 'const telegramPrivateUrl = url;'), { document, url });
    const active = url.endsWith('/test_only');
    assert.equal(action.hidden, !active);
    assert.equal(pending.hidden, active);
    assert.equal(link.href, active ? url : undefined);
  }
});
