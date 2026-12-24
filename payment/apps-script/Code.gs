/**
 * Book of Privacy — invoice and Book Key storage for the hosted Privacy Payment System.
 *
 * Backs a Google Sheet with two tabs:
 *   Invoices: id | owner | address | account | minor | amount | created | paid | key_hash
 *   Settings: name | value   (holds the generated signing secret when BOOK_SECRET is not set on Render)
 *
 * Script Properties:
 *   API_TOKEN  (required) long random secret; must equal APPS_SCRIPT_TOKEN on Render.
 *   SHEET_ID   (optional) spreadsheet id; if absent the bound spreadsheet is used.
 *
 * Deploy: Deploy > New deployment > Web app, Execute as: Me, Who has access: Anyone.
 * The server POSTs JSON {"token": ..., "action": ...}; responses are JSON {"ok": true, ...}.
 */

var INVOICE_HEADERS = ['id', 'owner', 'address', 'account', 'minor', 'amount', 'created', 'paid', 'key_hash'];
var NUMBER_COLUMNS = {account: true, minor: true, amount: true, created: true, paid: true};

function json_(data) {
  return ContentService.createTextOutput(JSON.stringify(data)).setMimeType(ContentService.MimeType.JSON);
}

function safeEqual_(a, b) {
  a = String(a || '');
  b = String(b || '');
  var diff = a.length ^ b.length;
  for (var i = 0; i < Math.max(a.length, b.length); i++) {
    diff |= (a.charCodeAt(i % (a.length || 1)) || 0) ^ (b.charCodeAt(i % (b.length || 1)) || 0);
  }
  return diff === 0 && a.length > 0;
}

function spreadsheet_() {
  var id = PropertiesService.getScriptProperties().getProperty('SHEET_ID');
  return id ? SpreadsheetApp.openById(id) : SpreadsheetApp.getActiveSpreadsheet();
}

function tab_(name, headers) {
  var book = spreadsheet_();
  var sheet = book.getSheetByName(name);
  if (!sheet) {
    sheet = book.insertSheet(name);
  }
  if (sheet.getLastRow() === 0) {
    sheet.getRange(1, 1, 1, headers.length).setNumberFormat('@').setValues([headers]);
  }
  return sheet;
}

/** Create the Invoices and Settings tabs. Safe to run repeatedly. */
function setup() {
  tab_('Invoices', INVOICE_HEADERS);
  tab_('Settings', ['name', 'value']);
}

function readInvoices_() {
  var sheet = tab_('Invoices', INVOICE_HEADERS);
  var last = sheet.getLastRow();
  if (last < 2) return [];
  var values = sheet.getRange(2, 1, last - 1, INVOICE_HEADERS.length).getValues();
  return values.map(function (cells, index) {
    var row = {_row: index + 2};
    INVOICE_HEADERS.forEach(function (name, column) {
      var value = cells[column];
      if (value === '' || value === null) value = null;
      else if (NUMBER_COLUMNS[name]) value = Number(value);
      else value = String(value);
      row[name] = value;
    });
    return row;
  }).filter(function (row) { return row.id; });
}

function publicRow_(row) {
  if (!row) return null;
  var out = {};
  INVOICE_HEADERS.forEach(function (name) { out[name] = row[name]; });
  return out;
}

function writeInvoice_(row) {
  var sheet = tab_('Invoices', INVOICE_HEADERS);
  var values = INVOICE_HEADERS.map(function (name) {
    var value = row[name];
    if (value === null || value === undefined) return '';
    return NUMBER_COLUMNS[name] ? Number(value) : String(value);
  });
  var target = sheet.getLastRow() + 1;
  var range = sheet.getRange(target, 1, 1, INVOICE_HEADERS.length);
  range.setNumberFormat('@');
  range.setValues([values]);
}

function isText_(value, pattern) {
  return typeof value === 'string' && pattern.test(value);
}

function doPost(e) {
  var props = PropertiesService.getScriptProperties();
  var expected = props.getProperty('API_TOKEN');
  var req;
  try {
    req = JSON.parse(e.postData.contents);
  } catch (error) {
    return json_({ok: false, error: 'bad request'});
  }
  if (!expected || expected.length < 16 || !req || !safeEqual_(req.token, expected)) {
    return json_({ok: false, error: 'unauthorized'});
  }

  var lock = LockService.getScriptLock();
  lock.waitLock(30000);
  try {
    var rows = readInvoices_();
    var found;
    switch (req.action) {
      case 'secret':
        var settings = tab_('Settings', ['name', 'value']);
        var last = settings.getLastRow();
        var secret = '';
        if (last >= 2) {
          settings.getRange(2, 1, last - 1, 2).getValues().forEach(function (cells) {
            if (cells[0] === 'secret') secret = String(cells[1]);
          });
        }
        if (!/^[0-9a-f]{64}$/.test(secret)) {
          secret = (Utilities.getUuid() + Utilities.getUuid()).replace(/-/g, '').toLowerCase();
          var target = settings.getLastRow() + 1;
          settings.getRange(target, 1, 1, 2).setNumberFormat('@').setValues([['secret', secret]]);
        }
        return json_({ok: true, secret: secret});

      case 'by_owner':
        found = rows.filter(function (row) { return row.owner === req.owner; })[0];
        return json_({ok: true, row: publicRow_(found)});

      case 'create':
        var input = req.row || {};
        if (!isText_(input.id, /^[0-9a-f]{32}$/) || !isText_(input.owner, /^[A-Za-z0-9_-]{16,128}$/) ||
            !isText_(input.address, /^8[1-9A-HJ-NP-Za-km-z]{94}$/) ||
            ![input.account, input.minor, input.amount, input.created].every(function (n) {
              return typeof n === 'number' && isFinite(n) && Math.floor(n) === n && n >= 0;
            })) {
          return json_({ok: false, error: 'invalid invoice'});
        }
        // One invoice per browser owner: an existing invoice wins.
        found = rows.filter(function (row) { return row.owner === input.owner; })[0];
        if (found) return json_({ok: true, row: publicRow_(found), existing: true});
        if (rows.some(function (row) {
          return row.id === input.id || row.address === input.address ||
            (row.account === input.account && row.minor === input.minor);
        })) {
          return json_({ok: false, error: 'duplicate invoice'});
        }
        var fresh = {id: input.id, owner: input.owner, address: input.address, account: input.account,
                     minor: input.minor, amount: input.amount, created: input.created, paid: null, key_hash: null};
        writeInvoice_(fresh);
        return json_({ok: true, row: fresh});

      case 'owned':
        found = rows.filter(function (row) { return row.id === req.id && row.owner === req.owner; })[0];
        return json_({ok: true, row: publicRow_(found)});

      case 'get':
        found = rows.filter(function (row) { return row.id === req.id; })[0];
        return json_({ok: true, row: publicRow_(found)});

      case 'mark_paid':
        if (typeof req.paid !== 'number' || !isText_(req.key_hash, /^[0-9a-f]{64}$/)) {
          return json_({ok: false, error: 'invalid payment'});
        }
        found = rows.filter(function (row) { return row.id === req.id; })[0];
        if (!found) return json_({ok: false, error: 'unknown invoice'});
        if (found.paid === null) {
          var sheet = tab_('Invoices', INVOICE_HEADERS);
          sheet.getRange(found._row, 8, 1, 2).setNumberFormat('@')
            .setValues([[String(req.paid), req.key_hash]]);
          found.paid = req.paid;
          found.key_hash = req.key_hash;
        }
        return json_({ok: true, row: publicRow_(found)});

      case 'paid_by_key_hash':
        if (!isText_(req.key_hash, /^[0-9a-f]{64}$/)) return json_({ok: true, row: null});
        found = rows.filter(function (row) { return row.paid !== null && row.key_hash === req.key_hash; })[0];
        return json_({ok: true, row: publicRow_(found)});

      default:
        return json_({ok: false, error: 'unknown action'});
    }
  } catch (error) {
    return json_({ok: false, error: 'storage error'});
  } finally {
    try { SpreadsheetApp.flush(); } finally { lock.releaseLock(); }
  }
}

function doGet() {
  // No data is exposed over GET.
  return json_({ok: true, service: 'book-of-privacy-storage'});
}
