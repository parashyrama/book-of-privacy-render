// Static demo only. A server adapter must replace this entire implementation.
const demoApi = (() => {
  const price = '0.01';
  const prefix = 'book-demo-v1:';
  const memory = new Map();
  function read(name, session = false) {
    try {
      return JSON.parse((session ? sessionStorage : localStorage).getItem(prefix + name));
    } catch {
      return memory.get(name);
    }
  }
  function save(name, value, session = false) {
    memory.set(name, value);
    try {
      (session ? sessionStorage : localStorage).setItem(prefix + name, JSON.stringify(value));
      return true;
    } catch {
      return false;
    }
  }
  const randomId = () => Array.from(crypto.getRandomValues(new Uint8Array(10)),
    byte => byte.toString(16).padStart(2, '0')).join('');
  const pending = () => read('invoice');
  const sessionKey = () => read('session', true);
  const active = () => Boolean(sessionKey());
  function update(invoice) {
    const saved = save('invoice', invoice);
    return { ...invoice, saved };
  }
  function invoice() {
    const current = pending();
    if (current?.id) return update(current);
    return update({ id: 'SIM-' + randomId(), amount: price,
      address: 'DEMO-ONLY-NO-XMR-' + randomId(), stage: 'waiting', count: 0 });
  }
  function simulate(stage, count = 0) {
    return update({ ...invoice(), stage, count });
  }
  function claim() {
    const current = pending();
    if (current?.stage !== 'confirmed') return;
    const key = current.key || 'DEMO-BOOK-' + randomId();
    update({ ...current, key });
    save('session', key.trim(), true);
    return key;
  }
  function verify(key) {
    // Format simulation only. No entitlement or protected resource exists here.
    if (!/^DEMO-BOOK-[0-9a-f]{20}$/.test(key.trim())) return false;
    save('session', key.trim(), true);
    return true;
  }
  function chapter(bn) {
    if (!active()) return null;
    return bn
      ? 'নমুনা অধ্যায় · সংযোগ হারালে আপনার কোন কাজগুলো চলতে পারে? নিজের যন্ত্রে থাকা একটি নোট খুলুন। কোন তথ্য হাতের কাছে আছে আর কোনটির জন্য ইন্টারনেট দরকার, তা লিখুন।'
      : 'Demo chapter · Imagine losing your connection halfway through a research project. Open a note saved on your device. Which questions can you answer with the material you already have? Which ones need a live connection?';
  }
  return { price, sessionKey, invoice, pending, simulate, claim, verify, active, chapter,
    expire: () => save('session', false, true) };
})();
