const element = id => document.getElementById(id);
let step = 0;
let key;
let signedIn = false;

function simulate(path, data) {
  switch (path) {
    case 'invoices':
      step = 0;
      return { id: 'DEMO-001', amount: 10000000000 };
    case 'advance':
      step = Math.min(2, step + 1);
      return;
    case 'invoices/DEMO-001/status':
      return { stage: ['waiting', 'confirming', 'confirmed'][step], count: 1, required: 10 };
    case 'access/claim':
      if (step !== 2) throw new Error('Unconfirmed');
      key ??= 'DEMO-' + crypto.randomUUID();
      signedIn = true;
      return { key };
    case 'access/verify':
      if (!key || data.key !== key) throw new Error('401');
      signedIn = true;
      return {};
    case 'access/session':
    case 'access/recover':
      if (!signedIn) throw new Error('401');
      return { key };
    default:
      throw new Error('Unknown demo operation');
  }
}

function renderDemo() {
  element('access').close();
  element('buy').hidden = element('verify').hidden = signedIn;
  element('saveAgain').hidden = element('endDemo').hidden = !signedIn;
  element('summary').textContent = signedIn
    ? 'Demo access granted. Save your key, sign out and verify it here before refreshing the page.'
    : 'Signed out. Verify your demo key or start another test invoice.';
}

const client = paymentClient({
  simulate,
  load: () => simulate('access/session'),
  onOpen: renderDemo
});
element('verify').onclick = client.restore;
element('endDemo').onclick = () => {
  signedIn = false;
  renderDemo();
};
element('copyDonation').onclick = async event => {
  const address = element('donation');
  const button = event.currentTarget;
  try {
    await navigator.clipboard.writeText(address.value);
    button.textContent = 'Address copied';
  } catch {
    address.select();
    button.textContent = 'Address selected. Use Copy';
  }
};
