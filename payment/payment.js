function paymentClient({ renderPrices = () => {}, refreshPrices = () => {},
  simulate, load, onOpen, openLabel = 'Done' }) {
  const byId = id => document.getElementById(id);
  const modal = byId('access');
  const panel = byId('panel');
  const notice = byId('notice');
  const bn = () => document.documentElement.lang === 'bn';
  const tr = (english, bangla) => bn() ? bangla : english;
  function show(title, content) {
    notice.textContent = '';
    byId('heading').textContent = title;
    panel.innerHTML = content;
    if (!modal.open) modal.showModal();
    modal.scrollTop = 0;
    byId('heading').focus({ preventScroll: true });
  }
  byId('closeAccess').onclick = () => modal.close();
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
  panel.addEventListener('click', event => {
    const field = event.target.dataset.copy;
    if (field) copy(field);
  });
  let timer;
  let generation = 0;
  const format = atomic => (atomic / 1e12).toFixed(12).replace(/0+$/, '').replace(/\.$/, '');

  async function api(path, data) {
    if (simulate) return simulate(path, data);
    const response = await fetch('/api/' + path, {
      method: data ? 'POST' : 'GET',
      headers: data ? { 'Content-Type': 'application/json' } : {},
      body: data ? JSON.stringify(data) : undefined,
      cache: 'no-store'
    });
    if (!response.ok) throw new Error(String(response.status));
    return response.json();
  }

  function stop() {
    clearTimeout(timer);
    generation++;
  }
  modal.onclose = () => {
    stop();
    panel.replaceChildren();
  };
  function deliver(key) {
    show(simulate ? 'Simulation complete' : 'Payment Successful', `
      <p>${simulate ? 'Save this demo key to test sign-in in this tab.' : 'Your payment has been verified. Save your access key.'}</p>
      <label for="key">Your Private Access Key</label>
      <textarea id="key" readonly rows="4" spellcheck="false"></textarea>
      <p>Keep this key safe. Anyone who possesses it may be able to use your access.</p>
      <div class="actions"><button data-copy="key">Copy Access Key</button>
      <button id="download">Download Access Key</button></div>
      <button id="finishPayment" class="primary wide">Done</button>`);
    byId('key').value = key;
    byId('download').onclick = () => {
      const link = document.createElement('a');
      link.href = URL.createObjectURL(new Blob([key], {type: 'text/plain'}));
      link.download = simulate ? 'demo-key.txt' : 'access-key.txt';
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    };
    byId('finishPayment').textContent = openLabel;
    byId('finishPayment').onclick = async () => {
      try {
        await load();
        onOpen();
      } catch {
        notice.textContent = 'Save your key. Access is temporarily unavailable.';
      }
    };
  }

  async function checkout() {
    stop();
    const current = generation;
    show('Unlock with Monero', '<p>Checking your invoice…</p>');
    try {
      const invoice = await api('invoices', {});
      if (current !== generation) return;
      const base = 'invoices/' + invoice.id;
      show('Unlock with Monero', `
        <div class="ref">Invoice ${invoice.id}</div>
        <div id="payment" hidden>
           ${simulate ? '<p>Test amount: 0.01 XMR. No money will move.</p>' : `<div class="invoice">
            <img src="/api/${base}/qr" alt="Invoice receiving address" style="width:100%;max-width:260px;margin:auto">
            <div class="details">
              <label for="amount">Amount · XMR</label>
              <div class="field"><input id="amount" readonly>
                <button data-copy="amount" aria-label="Copy amount">Copy</button>
              </div>
              <div class="quote"></div>
            </div>
          </div>
          <label for="destination">Your invoice address · Monero mainnet</label>
          <textarea id="destination" rows="5" readonly spellcheck="false"></textarea>
          <button data-copy="destination">Copy address</button>
          <p>Scan the address and enter the exact XMR amount. Keep this browser’s cookies until you save your key.</p>`}
        </div>
        <div class="status" role="status" id="stage">Checking payment…</div>
        <button id="retry" class="wide">Check again</button>`);
      if (simulate) {
        byId('retry').textContent = 'Simulate payment';
      } else {
        byId('destination').value = invoice.address;
        byId('amount').value = format(invoice.amount);
        panel.querySelector('.quote').dataset.amount = format(invoice.amount);
        refreshPrices();
      }
      async function poll() {
        if (current !== generation) return;
        clearTimeout(timer);
        byId('retry').disabled = true;
        try {
          const state = await api(base + '/status');
          if (current !== generation) return;
          byId('payment').hidden = !['waiting', 'insufficient'].includes(state.stage);
          if (!simulate && !byId('payment').hidden) {
            const amount = format(invoice.amount - state.received);
            byId('amount').value = amount;
            panel.querySelector('.quote').dataset.amount = amount;
            renderPrices();
          }
          if (state.stage === 'confirmed') {
            const result = await api('access/claim', {id: invoice.id});
            if (current !== generation) return;
            deliver(result.key);
            return;
          }
          const labels = {
            waiting: 'Waiting for payment',
            insufficient: 'Received ' + format(state.received) + ' XMR. The amount above is the remaining balance. Check pending transfers before paying more.',
            detected: tr('Payment detected! Waiting for the first confirmation (usually 1–2 minutes) — Chapter 8 will unlock automatically.', 'পেমেন্ট পাওয়া গেছে! প্রথম কনফার্মেশনের জন্য অপেক্ষা করা হচ্ছে (সাধারণত ১–২ মিনিট) — অধ্যায় ৮ স্বয়ংক্রিয়ভাবে আনলক হবে।'),
            confirming: tr('Confirming payment · ' + state.count + ' of ' + state.required + ' confirmation · Chapter 8 will unlock automatically.', 'পেমেন্ট নিশ্চিত হচ্ছে · ' + state.required + 'টির মধ্যে ' + state.count + 'টি কনফার্মেশন · অধ্যায় ৮ স্বয়ংক্রিয়ভাবে আনলক হবে।')
          };
          byId('stage').textContent = labels[state.stage];
        } catch {
          if (current !== generation) return;
          byId('payment').hidden = true;
          byId('stage').textContent = 'Verification unavailable. Keep this invoice and retry. Do not pay again.';
        }
        byId('retry').disabled = false;
        if (!simulate) timer = setTimeout(poll, 20000);
      }
      byId('retry').onclick = () => {
        if (simulate) {
          simulate('advance');
          byId('retry').textContent = 'Simulate remaining confirmations';
        }
        poll();
      };
      poll();
    } catch {
      if (current !== generation) return;
      show('Checkout unavailable', '<p>The local wallet or payment server is unavailable. If you already paid, keep your browser cookies and retry later.</p><button id="retry">Retry</button>');
      byId('retry').onclick = checkout;
    }
  }

  function restore() {
    show('Verify access key', `<form id="restore">
      <label for="credential">Paste Access Key</label>
      <div class="field"><input type="password" id="credential" autocomplete="off" required maxlength="100">
      <button type="button" id="paste">Paste</button></div>
      <label for="file">Upload Saved Access Key File</label>
      <input id="file" type="file" accept=".txt,text/plain">
      <button class="primary wide">Verify key</button></form>`);
    const input = byId('credential');
    byId('paste').onclick = async () => {
      try { input.value = (await navigator.clipboard.readText()).trim(); }
      catch { input.focus(); notice.textContent = 'Paste into the field or choose your file.'; }
    };
    byId('file').onchange = async event => {
      const file = event.target.files[0];
      input.value = '';
      if (!file || file.size > 1024) return notice.textContent = 'Choose a small key file.';
      try { input.value = (await file.text()).trim(); }
      catch { notice.textContent = 'Unable to read key file.'; }
    };
    byId('restore').onsubmit = async event => {
      event.preventDefault();
      try {
        await api('access/verify', {key: input.value.trim()});
        await load();
        onOpen();
      } catch (error) {
        notice.textContent = error.message === '401' ? 'Invalid access key.' : 'Server unavailable. Retry later.';
      }
    };
  }
  byId('saveAgain').onclick = async () => {
    try {
      const result = await api('access/recover', {});
      deliver(result.key);
    } catch {
      show('Key recovery', '<p>Reopen the original purchase in the browser you paid with, or use your downloaded key.</p>');
    }
  };
  byId('buy').onclick = checkout;
  byId('endDemo').onclick = async () => {
    try {
      await api('logout', {});
      location.reload();
    } catch { byId('endDemo').textContent = 'Sign out failed. Retry'; }
  };
  return { api, restore };
}

if (document.getElementById('verify') && !document.body.hasAttribute('data-demo')) {
  const byId = id => document.getElementById(id);
  function verified() {
    byId('access').close();
    byId('buy').hidden = true;
    byId('verify').hidden = true;
    byId('saveAgain').hidden = false;
    byId('endDemo').hidden = false;
    byId('summary').textContent = 'Access verified. Keep your key for future visits.';
  }
  const { api, restore } = paymentClient({
    load: () => api('access/session'),
    onOpen: verified
  });
  byId('verify').onclick = restore;
  api('access/session').then(verified).catch(error => {
    if (error.message !== '401') byId('result').textContent = 'Payment service unavailable.';
  });
}
