function bookPrices(price, bn, tr) {
  const referenceRate = 334.37 / 0.9996;
  let quote;
  let lastAttempt = 0;


  function renderPrices() {
    const recent = quote && Date.now() - quote.time < 600000;
    const rate = recent ? quote.rate : referenceRate;
    const timestamp = recent
      ? new Date(quote.time).toLocaleString(bn() ? 'bn-BD' : 'en-GB', { dateStyle: 'medium', timeStyle: 'short' })
      : tr('Example · 12 Dec 2026 · offline reference', 'উদাহরণ · ১২ ডিসেম্বর ২০২৬ · অফলাইন তথ্য');
    document.querySelectorAll('.quote').forEach(box => {
      const amount = box.dataset.amount || price;
      const source = document.createElement('small');
      const link = document.createElement('a');
      link.href = 'https://www.coingecko.com/en/coins/monero';
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.textContent = 'CoinGecko';
      source.append(link, ' · ', timestamp);
      box.replaceChildren(amount + ' XMR ≈ ' + (Number(amount) * rate).toFixed(2) + ' USDT', source);
    });
  }

  async function refreshPrices() {
    renderPrices();
    if (document.hidden || Date.now() - lastAttempt < 60000) return;
    lastAttempt = Date.now();
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 8000);
    try {
      const response = await fetch('https://api.coingecko.com/api/v3/simple/price?ids=monero,tether&vs_currencies=usd&include_last_updated_at=true', {
        credentials: 'omit', referrerPolicy: 'no-referrer', signal: controller.signal
      });
      if (!response.ok) return;
      const { monero, tether } = await response.json();
      for (const coin of [monero, tether]) {
        if (!Number.isFinite(coin?.usd) || coin.usd <= 0 || !Number.isFinite(coin.last_updated_at)) return;
        const age = Date.now() - coin.last_updated_at * 1000;
        if (age < -60000 || age >= 600000) return;
      }
      quote = { rate: monero.usd / tether.usd, time: Math.min(monero.last_updated_at, tether.last_updated_at) * 1000 };
      renderPrices();
    } catch {
      // The dated example remains available offline.
    } finally {
      clearTimeout(timeout);
    }
  }
  return { renderPrices, refreshPrices };
}
