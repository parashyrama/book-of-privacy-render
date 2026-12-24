(() => {
  const byId = id => document.getElementById(id);
  const nav = document.querySelector('a[href="#nandi"]');
  const bn = () => document.documentElement.lang === 'bn';
  const tr = (english, bangla) => bn() ? bangla : english;
  const theme = byId('theme');
  function setTheme(dark) {
    document.documentElement.classList.toggle('dark', dark);
    theme.setAttribute('aria-pressed', String(dark));
    theme.textContent = dark ? '☀' : '☾';
  }
  setTheme(matchMedia('(prefers-color-scheme: dark)').matches);
  theme.onclick = () => setTheme(!document.documentElement.classList.contains('dark'));

  const { renderPrices, refreshPrices } = bookPrices('0.01', bn, tr);
  let chapter;
  function reader() {
    const open = Boolean(chapter);
    byId('gate').hidden = open;
    byId('sample').hidden = !open;
    byId('saveAgain').hidden = !open;
    byId('saveAgain').textContent = tr('Save my key', 'চাবি সংরক্ষণ করুন');
    byId('content').innerHTML = open ? chapter[bn() ? 'bn' : 'en'] : '';
    byId('content').querySelector('[data-i18n]')?.removeAttribute('data-i18n');
    byId('offer').textContent = tr('One-time payment · Monero only', 'একবারের মূল্য · শুধু Monero');
    byId('endDemo').textContent = tr('Sign out', 'সাইন আউট');
    nav.classList.toggle('locked', !open);
    nav.setAttribute('aria-label', nav.textContent + (open ? '' : tr(', locked', ', লক করা')));
    document.querySelectorAll('[data-return]').forEach(button => {
      button.textContent = open ? tr('Open My Book', 'আমার বই খুলুন') : tr('Already Purchased?', 'আগেই কিনেছেন?');
    });
    renderPrices();
    updateProgress();
  }

  function openBook() {
    if (byId("access").open) byId("access").close();
    reader();
    byId('nandi').scrollIntoView();
  }


  const { api, restore } = paymentClient({
    renderPrices, refreshPrices,
    openLabel: 'Open My Book',
    onOpen: openBook,
    async load() {
      chapter = await api('books/privacy/chapters/8');
      reader();
    }
  });
  document.querySelectorAll('[data-return]').forEach(button => {
    button.onclick = () => chapter ? openBook() : restore();
  });
  document.querySelectorAll('[data-language]').forEach(button => button.addEventListener('click', reader));
  new IntersectionObserver(([entry]) => {
    if (entry.isIntersecting) refreshPrices();
  }).observe(byId('gate'));
  reader();
  api('books/privacy/chapters/8').then(content => {
    chapter = content;
    reader();
  }).catch(() => {});
})();
