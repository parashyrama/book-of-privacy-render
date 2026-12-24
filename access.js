(() => {
  const byId = id => document.getElementById(id);
  const modal = byId('access');
  const panel = byId('panel');
  const notice = byId('notice');
  const nav = document.querySelector('a[href="#nandi"]');
  const bn = () => document.documentElement.lang === 'bn';
  const tr = (english, bangla) => bn() ? bangla : english;
  const api = demoApi;
  let gateVisible = false;
  const { renderPrices, refreshPrices } = bookPrices(api.price, bn, tr);
  const theme = byId('theme');
  function setTheme(dark) {
    document.documentElement.classList.toggle('dark', dark);
    theme.setAttribute('aria-pressed', String(dark));
    theme.textContent = dark ? '☀' : '☾';
  }
  setTheme(matchMedia('(prefers-color-scheme: dark)').matches);
  theme.onclick = () => setTheme(!document.documentElement.classList.contains('dark'));

  function reader() {
    const open = api.active();
    const invoice = api.pending();
    byId('gate').hidden = open;
    byId('sample').hidden = !open;
    byId('demoText').textContent = api.chapter(bn()) || '';
    byId('saveAgain').textContent = tr('View demo key', 'নমুনা চাবি দেখুন');
    byId('endDemo').textContent = tr('End demo session', 'নমুনা সেশন শেষ করুন');
    nav.classList.toggle('locked', !open);
    nav.setAttribute('aria-label', nav.textContent + (open ? tr(', demo unlocked', ', নমুনা খোলা') : tr(', locked', ', লক করা')));
    renderPrices();
    byId('offer').textContent = tr('One-time access · XMR only · Demo', 'একবারের মূল্য · শুধু XMR · নমুনা');
    byId('buy').textContent = tr('Unlock Complete Book', 'সম্পূর্ণ বই খুলুন');
    byId('startDemo').textContent = invoice?.key ? tr('Restore demo access', 'নমুনা আবার খুলুন')
      : invoice ? tr('Resume simulation', 'সিমুলেশন চালিয়ে যান') : tr('Try unlock simulation', 'সিমুলেশন দেখুন');
    document.querySelectorAll('[data-return]').forEach(button => {
      button.textContent = open ? tr('Open My Book', 'আমার বই খুলুন') : tr('Already Purchased?', 'আগেই কিনেছেন?');
    });
    updateProgress();
  }
  document.querySelectorAll('[data-language]').forEach(button => button.addEventListener('click', reader));
  function show(title, content) {
    notice.textContent = '';
    byId('heading').textContent = title;
    panel.innerHTML = content;
    if (!modal.open) modal.showModal();
    modal.scrollTop = 0;
    byId('heading').focus({ preventScroll: true });
  }
  byId('closeAccess').onclick = () => modal.close();
  modal.onclose = () => {
    panel.replaceChildren();
    reader();
  };
  function openBook() {
    if (!api.active()) return restore('Reading session expired. Restore it with your demo key.');
    if (modal.open) modal.close();
    reader();
    const chapter = byId('nandi');
    chapter.tabIndex = -1;
    chapter.focus({ preventScroll: true });
    chapter.scrollIntoView();
  }
  async function copy(field, feedback = notice) {
    const input = byId(field);
    try {
      await navigator.clipboard.writeText(input.value);
      feedback.textContent = tr('Copied to clipboard.', 'কপি হয়েছে।');
    } catch {
      input.select();
      feedback.textContent = tr('Text selected. Use your device’s Copy command.', 'লেখা নির্বাচন করা হয়েছে। কপি করুন।');
    }
  }
  function copyField(id, label, action) {
    const control = id === 'address'
      ? '<textarea id="address" rows="2" readonly></textarea>'
      : '<input id="amount" readonly>';
    return `<label for="${id}">${label}</label><div class="field">
      ${control}<button data-copy="${id}" aria-label="${action}">Copy</button></div>`;
  }
  panel.addEventListener('click', event => {
    const field = event.target.dataset.copy;
    if (field) copy(field);
  });
  function ownership() {
    const key = api.sessionKey() || api.claim();
    if (!key) return checkout();
    reader();
    show('Payment Successful', `
      <p>Your Book of Privacy is now unlocked.</p>
      <p class="status done">Book unlocked · Demo edition</p>
      <label for="key">Your Private Access Key</label>
      <textarea readonly rows="2" id="key"></textarea>
      <p>Example credential only. Keep this key safe. Anyone who possesses it may be able to access your book.</p>
      <div class="actions"><button data-copy="key">Copy Access Key</button>
      <button id="download">Download Access Key</button></div>
      <button class="primary wide" id="openBook">Open My Book</button>`);
    byId('key').value = key;
    byId('download').onclick = () => {
      const link = document.createElement('a');
      link.href = URL.createObjectURL(new Blob([key], { type: 'text/plain' }));
      link.download = 'book-of-privacy-demo.txt';
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
      notice.textContent = 'Demo key download requested.';
    };
    byId('openBook').onclick = openBook;
  }
  const issues = {
    insufficient: 'Insufficient payment',
    network: 'Network connection lost',
    delay: 'Payment confirmation delayed',
    offline: 'Local book server temporarily offline',
    unavailable: 'Payment unavailable'
  };
  const states = {
    waiting: 'Waiting for payment',
    detected: 'Payment detected',
    confirming: 'Confirming payment',
    confirmed: 'Payment confirmed'
  };
  function checkout() {
    const invoice = api.invoice();
    if (invoice.key) return restore('This demo invoice was already claimed. Use the saved example key.');
    const { stage, count } = invoice;
    const done = stage === 'confirmed';
    show('Unlock with Monero', `
      <p class="book">Book of Privacy · Private Communication and Digital Asset Security</p>
      <div class="invoice">
        <div class="placeholder" role="img" aria-label="Non-scannable demo QR placeholder">
          <b>Ⓜ</b> QR preview <small>Disabled in demo</small>
        </div>
        <div class="details">
          <div class="ref">Invoice <span id="reference"></span></div>
          ${copyField('amount', 'One-time amount · XMR', 'Copy amount')}
          <div class="quote"></div>
          ${copyField('address', 'Mock receiving address', 'Copy payment address')}
        </div>
      </div>
      <div role="status" class="status ${done ? 'done' : ''}">
        ${states[stage]}
        ${stage === 'confirming' ? ` · ${count} of 3 <progress aria-label="Simulated confirmations" value="${count}" max="3"></progress>` : ''}
      </div>
      <p id="help"></p>
      <div class="actions"><button id="advance" class="primary"></button>
      ${done ? '' : '<button id="check">Check status</button>'}</div>
      <p id="storage"></p>
      ${done ? '' : `<details><summary>Development · Simulate a problem</summary>
        <div class="actions">${Object.entries(issues).map(([id, label]) =>
          `<button data-issue="${id}">${label}</button>`).join('')}</div></details>`}`);
    byId('reference').textContent = invoice.id;
    byId('amount').value = invoice.amount;
    panel.querySelector('.quote').dataset.amount = invoice.amount;
    refreshPrices();
    byId('address').value = invoice.address;
    byId('storage').textContent = invoice.saved
      ? 'This demo invoice is saved in this browser.' : 'Storage unavailable. Keep this tab open to resume.';
    const instructions = {
      waiting: 'No payment received. Use the simulation button to test this invoice without a wallet.',
      detected: 'The demo wallet detected an incoming payment. Simulate confirmations to continue.',
      confirming: 'Each simulation adds one confirmation. You can close this window and resume later.',
      confirmed: 'All three simulated confirmations received. Collect your example key below.'
    };
    const next = byId('advance');
    byId('help').textContent = instructions[stage];
    next.textContent = done ? 'Receive Private Access Key' :
      stage === 'waiting' ? 'Simulate payment detection' : 'Simulate confirmation';
    next.onclick = () => {
      if (done) return ownership();
      if (stage === 'waiting') api.simulate('detected');
      else api.simulate(count === 2 ? 'confirmed' : 'confirming', count + 1);
      checkout();
      if (byId('advance')) byId('advance').focus();
    };
    if (!done) {
      byId('check').onclick = () => {
        checkout();
        notice.textContent = 'Checked the same demo invoice. No additional payment is needed.';
      };
      panel.querySelectorAll('[data-issue]').forEach(button => {
        button.onclick = () => {
          show(issues[button.dataset.issue], `
            <p>Keep this invoice. Do not send another payment. Check the same invoice again when service resumes.</p>
            <p class="ref" id="reference"></p>
            <button class="primary" id="retry">Check again</button>`);
          byId('reference').textContent = invoice.id;
          byId('retry').onclick = checkout;
        };
      });
    }
  }
  function restore(message = '') {
    show('Open My Book', `
      <p>Use only a demo key from this reader. No account required.</p>
      <form id="restore">
        <label for="credential">Paste Access Key</label>
        <div class="field"><input id="credential" autocomplete="off" spellcheck="false" required maxlength="100">
        <button type="button" id="paste">Paste</button></div>
        <label for="file">Upload Saved Access Key File</label>
        <input id="file" type="file" accept=".txt,text/plain">
        <button class="primary wide">Unlock Book</button>
      </form>`);
    notice.textContent = message;
    const input = byId('credential');
    byId('paste').onclick = async () => {
      try {
        input.value = (await navigator.clipboard.readText()).trim();
      } catch {
        input.focus();
        notice.textContent = 'Paste directly into the field or choose your saved file.';
      }
    };
    byId('file').onchange = async event => {
      const file = event.target.files[0];
      if (!file) return;
      input.value = '';
      try {
        if (file.size > 1024) throw new Error();
        input.value = (await file.text()).trim();
        notice.textContent = 'File loaded. Select Unlock Book.';
      } catch {
        notice.textContent = 'Choose a small demo key text file.';
      }
    };
    byId('restore').onsubmit = event => {
      event.preventDefault();
      if (api.verify(input.value)) openBook();
      else notice.textContent = 'Invalid access key. Check your demo key or choose the saved file.';
    };
  }
  byId('saveAgain').onclick = ownership;
  const receiving = byId('receiving');
  const observePrices = () => {
    if (gateVisible || receiving.open || modal.querySelector('.quote')) refreshPrices();
  };
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => {
      gateVisible = entry.isIntersecting;
      observePrices();
    }).observe(byId('gate'));
  }
  document.addEventListener('visibilitychange', observePrices);
  setInterval(observePrices, 60000);
  byId('buy').onclick = () => {
    refreshPrices();
    byId('copyFeedback').textContent = '';
    receiving.showModal();
    receiving.scrollTop = 0;
  };
  byId('closeQr').onclick = () => receiving.close();
  byId('startDemo').onclick = () => {
    receiving.close();
    checkout();
  };
  byId('copyBook').onclick = () => copy('bookAddress', byId('copyFeedback'));
  document.querySelectorAll('[data-return]').forEach(button => {
    button.onclick = () => api.active() ? openBook() : restore();
  });
  byId('endDemo').onclick = () => {
    api.expire();
    reader();
    restore('Demo reading session expired. Restore it with your saved key.');
  };
  reader();
})();
