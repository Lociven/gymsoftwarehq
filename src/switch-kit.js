/* Gym switch kit. Inlined into switch-kit.html by build.py. No network calls, no storage.
   All file content reaches the page through textContent, never innerHTML. */
(function (root) {
'use strict';

/* ---------- reading ---------- */
function decode(bytes, forced) {
  if (forced && forced !== 'auto') return { text: new TextDecoder(forced).decode(bytes).replace(/^\uFEFF/, ''), enc: forced };
  if (bytes[0] === 0xFF && bytes[1] === 0xFE) return { text: new TextDecoder('utf-16le').decode(bytes), enc: 'utf-16le' };
  if (bytes[0] === 0xFE && bytes[1] === 0xFF) return { text: new TextDecoder('utf-16be').decode(bytes), enc: 'utf-16be' };
  try { return { text: new TextDecoder('utf-8', { fatal: true }).decode(bytes), enc: 'utf-8' }; } catch (e) { /* not UTF-8 */ }
  try {
    var ko = new TextDecoder('euc-kr', { fatal: true }).decode(bytes);
    if (/^[\x00-\x7F\uAC00-\uD7A3\u3130-\u318F]*$/.test(ko)) return { text: ko, enc: 'euc-kr' };
  } catch (e) { /* not Korean */ }
  return { text: new TextDecoder('windows-1252').decode(bytes), enc: 'windows-1252' };
}
function sniffDelimiter(text) {
  var n = { ',': 0, ';': 0, '\t': 0, '|': 0 }, q = false, lines = 0;
  for (var i = 0; i < text.length && lines < 10; i++) {
    var c = text[i];
    if (c === '"') q = !q;
    else if (!q && c === '\n') lines++;
    else if (!q && c in n) n[c]++;
  }
  return Object.keys(n).reduce(function (a, b) { return n[b] > n[a] ? b : a; }, ',');
}
/* Returns [{line, cells}]; line is the 1-based record number in the file. */
function parseCSV(text, delim) {
  text = text.replace(/^\uFEFF/, '');
  delim = delim || sniffDelimiter(text);
  var rows = [], row = [], cell = '', q = false, n = 0;
  function endRow() {
    row.push(cell); cell = ''; n++;
    if (row.some(function (c) { return c.trim() !== ''; })) rows.push({ line: n, cells: row });
    row = [];
  }
  for (var i = 0; i < text.length; i++) {
    var c = text[i];
    if (q) {
      if (c !== '"') cell += c;
      else if (text[i + 1] === '"') { cell += '"'; i++; }
      else q = false;
    } else if (c === '"' && cell.trim() === '') { q = true; cell = ''; }
    else if (c === delim) { row.push(cell); cell = ''; }
    else if (c === '\n' || c === '\r') { if (c === '\r' && text[i + 1] === '\n') i++; endRow(); }
    else cell += c;
  }
  if (cell !== '' || row.length) endRow();
  return { rows: rows, delimiter: delim, unclosedQuote: q };
}

/* ---------- column mapping ---------- */
var FIELDS = [
  ['first', 'First name', ['first name', 'firstname', 'first', 'given name', 'forename', '이름']],
  ['last', 'Last name', ['last name', 'lastname', 'last', 'surname', 'family name', '성']],
  ['full', 'Full name (if not split)', ['full name', 'fullname', 'name', 'member name', 'client name', 'client', 'member', 'customer name', '성명', '회원명']],
  ['email', 'Email', ['email', 'e mail', 'email address', 'e mail address', 'primary email', 'client email', 'member email', '이메일']],
  ['phone', 'Phone', ['phone', 'phone number', 'mobile', 'mobile phone', 'cell', 'cell phone', 'mobile number', 'primary phone', 'telephone', 'home phone', 'phone local number', '전화번호', '휴대폰', '연락처']],
  ['dob', 'Date of birth', ['date of birth', 'dob', 'birth date', 'birthdate', 'birthday', '생년월일']],
  ['gender', 'Gender', ['gender', 'sex', '성별']],
  ['status', 'Status', ['status', 'client status', 'member status', 'membership status', 'account status', '상태']],
  ['plan', 'Plan / membership', ['plan name', 'plan', 'membership', 'membership name', 'membership type', 'pricing option', 'pass name', '회원권']],
  ['start', 'Start / join date', ['start date', 'join date', 'joined', 'signup date', 'sign up date', 'member since', 'date joined', 'created', '가입일']],
  ['address', 'Address', ['address', 'street', 'street address', 'address line 1', 'address 1', '주소']],
  ['city', 'City', ['city', 'town', '도시']],
  ['state', 'State / region', ['state', 'province', 'region', 'county']],
  ['postal', 'Postal code', ['zip', 'zip code', 'postal code', 'postcode', 'zip postal code', '우편번호']],
  ['country', 'Country', ['country', '국가']],
  ['notes', 'Notes', ['notes', 'note', 'comments', '메모', '비고']]
];
var SENSITIVE = /credit ?card|card (number|no|num)\b|\bcvv\b|\bcvc\b|\biban\b|routing|bank account|account number|\bssn\b|social security|password/;
function norm(h) { return String(h).normalize('NFC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim(); }
function guessField(h) {
  h = norm(h);
  for (var i = 0; i < FIELDS.length; i++) if (FIELDS[i][2].indexOf(h) > -1) return FIELDS[i][0];
  return null;
}
/* Some exports put a report title above the header: pick the row that looks most like one. */
function findHeader(rows) {
  var best = 0, score = 0;
  rows.slice(0, 10).forEach(function (r, i) {
    var s = r.cells.filter(guessField).length;
    if (s > score) { score = s; best = i; }
  });
  return best;
}
function autoMap(header) {
  var m = {};
  FIELDS.forEach(function (f) {
    var best = -1, rank = 1e9;
    header.forEach(function (h, i) { var k = f[2].indexOf(norm(h)); if (k > -1 && k < rank) { rank = k; best = i; } });
    m[f[0]] = best;
  });
  if (m.first > -1 && m.last > -1) m.full = -1;
  else if (m.full > -1) m.first = m.last = -1;
  return m;
}
function luhn(d) {
  var s = 0, alt = false;
  for (var i = d.length - 1; i >= 0; i--) { var x = +d[i]; if (alt) { x *= 2; if (x > 9) x -= 9; } s += x; alt = !alt; }
  return s % 10 === 0;
}
function isSensitive(name, values) {
  if (SENSITIVE.test(norm(name))) return true;
  var filled = values.filter(function (v) { return v.trim(); });
  var hits = filled.filter(function (v) { var d = v.replace(/[ -]/g, ''); return /^\d{13,19}$/.test(d) && luhn(d); });
  return hits.length > 0 && hits.length >= filled.length / 2;
}

/* ---------- field checks: each returns {v: value to export, issue: text or ''} ---------- */
function checkEmail(raw) {
  var v = raw.replace(/^mailto:/i, '').replace(/[\u200B\u00A0]/g, '').trim().toLowerCase();
  if (!v) return { v: '', issue: 'Missing email' };
  if (!/^[^\s@,;:<>()"\[\]\\]+@[^\s@,;:<>()"\[\]\\_]+\.[^\s@.\d]{2,}$/.test(v) || /\.\.|^\.|\.@|@[.-]/.test(v)) return { v: v, issue: 'Invalid email' };
  if (/^(none|noemail|no-email|na|test|unknown)@|@(example|test|none|noemail)\./.test(v)) return { v: v, issue: 'Placeholder email?' };
  if (/@(gmial|gmal|gmai|gnail|hotmial|hotmai|yaho|yahooo|outlok|iclod)\.|\.(con|cmo|ocm|comm)$/.test(v)) return { v: v, issue: 'Email typo?' };
  return { v: v, issue: '' };
}
var COUNTRY = { US: ['1', '', 10, 10], GB: ['44', '0', 9, 10], AU: ['61', '0', 9, 9], KR: ['82', '0', 8, 10] };
/* style: 'intl' gives +15551234567, 'local' gives the national number without prefix */
function checkPhone(raw, country, style) {
  var v = raw.trim();
  if (!v) return { v: '', issue: 'Missing phone' };
  if (/^\d(\.\d+)?e\+?\d+$/i.test(v)) return { v: v, issue: 'Phone damaged by a spreadsheet (scientific notation)' };
  if (/[a-z\p{L}]/iu.test(v)) return { v: v, issue: 'Phone contains letters or an extension' };
  var intl = /^(\+|00)/.test(v), d = v.replace(/\(0\)/, intl ? '' : '0').replace(/\D/g, '');
  if (intl && v[0] !== '+') d = d.slice(2);
  var r = COUNTRY[country], nat = null;
  if (r && (!intl || d.indexOf(r[0]) === 0)) {
    nat = intl ? d.slice(r[0].length) : d;
    if (!intl && country === 'US' && nat.length === 11 && nat[0] === '1') nat = nat.slice(1);
    if (r[1] && nat[0] === r[1]) nat = nat.slice(1);
    if (nat.length < r[2] || nat.length > r[3] || (country === 'US' && !/^[2-9]..[2-9]/.test(nat))) return { v: v, issue: 'Invalid phone' };
    return { v: style === 'local' ? nat : '+' + r[0] + nat, issue: '' };
  }
  if (d.length < 7 || d.length > 15 || /^0+$/.test(d)) return { v: v, issue: 'Invalid phone' };
  if (!intl) return { v: d, issue: '' };
  return { v: '+' + d, issue: style === 'local' ? 'Phone is from another country' : '' };
}

var MONTHS = 'jan feb mar apr may jun jul aug sep oct nov dec'.split(' ');
function real(y, m, d) { var t = new Date(Date.UTC(y, m - 1, d)); return t.getUTCFullYear() === y && t.getUTCMonth() === m - 1 && t.getUTCDate() === d; }
function splitDate(raw) {
  var v = raw.trim().replace(/[T ]\d{1,2}:\d{2}.*$/, '').trim(), m;
  if ((m = v.match(/^(\d{4})\s*[-\/.년]\s*(\d{1,2})\s*[-\/.월]\s*(\d{1,2})\s*[일.]?$/))) return { y: +m[1], m: +m[2], d: +m[3], kind: 'year first' };
  if ((m = v.match(/^(\d{1,2})[-\/.](\d{1,2})[-\/.](\d{4}|\d{2})$/))) return { a: +m[1], b: +m[2], y: +m[3], short: m[3].length === 2, kind: 'numeric' };
  if ((m = v.match(/^([a-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})$/i)) && MONTHS.indexOf(m[1].slice(0, 3).toLowerCase()) > -1) return { y: +m[3], m: MONTHS.indexOf(m[1].slice(0, 3).toLowerCase()) + 1, d: +m[2], kind: 'month name' };
  if ((m = v.match(/^(\d{1,2})(?:st|nd|rd|th)?[\s-]+([a-z]{3,9})\.?,?[\s-]+(\d{4})$/i)) && MONTHS.indexOf(m[2].slice(0, 3).toLowerCase()) > -1) return { y: +m[3], m: MONTHS.indexOf(m[2].slice(0, 3).toLowerCase()) + 1, d: +m[1], kind: 'month name' };
  if (/^\d{5}(\.\d+)?$/.test(v) && +v > 10000 && +v < 60000) { var t = new Date(Date.UTC(1899, 11, 30) + Math.floor(+v) * 864e5); return { y: t.getUTCFullYear(), m: t.getUTCMonth() + 1, d: t.getUTCDate(), kind: 'spreadsheet serial number' }; }
  return null;
}
/* Looks at a whole column: 25/12/2020 proves day first, 12/25/2020 proves month first. */
function dateProfile(values) {
  var kinds = {}, day = 0, month = 0, unsure = 0;
  values.forEach(function (v) {
    var p = v.trim() && splitDate(v);
    if (!p) return;
    var k = p.kind;
    if (k === 'numeric') { if (p.a > 12) { day++; k = 'day first'; } else if (p.b > 12) { month++; k = 'month first'; } else if (p.a !== p.b) { unsure++; k = 'numeric, order unclear'; } else k = 'numeric'; }
    kinds[k] = (kinds[k] || 0) + 1;
  });
  return { kinds: kinds, unsure: unsure, order: day && !month ? 'dmy' : month && !day ? 'mdy' : null, conflict: !!(day && month) };
}
function pad(n) { return (n < 10 ? '0' : '') + n; }
function fmtDate(p, f) {
  return f === 'mdy' ? pad(p.m) + '/' + pad(p.d) + '/' + p.y : f === 'dmy' ? pad(p.d) + '/' + pad(p.m) + '/' + p.y : p.y + '-' + pad(p.m) + '-' + pad(p.d);
}
function checkDate(raw, order, out, isBirth, now) {
  var v = raw.trim();
  if (!v) return { v: '', issue: '' };
  var p = splitDate(v), issue = '';
  if (!p) return { v: v, issue: 'Unreadable date' };
  if (p.kind === 'numeric') {
    var o = p.a > 12 ? 'dmy' : p.b > 12 ? 'mdy' : p.a === p.b ? 'mdy' : order;
    if (!o) return { v: v, issue: 'Unclear date: day or month first?' };
    p.m = o === 'mdy' ? p.a : p.b; p.d = o === 'mdy' ? p.b : p.a;
    if (p.short) { p.y += p.y > now.getFullYear() % 100 ? 1900 : 2000; issue = 'Two-digit year: check the century'; }
  }
  if (p.kind === 'spreadsheet serial number') issue = 'Date was a spreadsheet serial number: check it';
  if (!real(p.y, p.m, p.d)) return { v: v, issue: 'Impossible date' };
  if (isBirth && (p.y < 1900 || Date.UTC(p.y, p.m - 1, p.d) > now.getTime())) return { v: v, issue: 'Birth date out of range' };
  return { v: fmtDate(p, out), issue: issue };
}
function splitName(full) {
  var v = full.trim().replace(/\s+/g, ' '), i = v.indexOf(',');
  if (i > -1) return { first: v.slice(i + 1).trim(), last: v.slice(0, i).trim(), issue: '' };
  var p = v.split(' ');
  if (p.length < 2) return { first: v, last: '', issue: '' };
  return { first: p.slice(0, -1).join(' '), last: p[p.length - 1], issue: p.length > 2 ? 'Name has 3+ words: check the split' : '' };
}
function genderWord(v) { v = v.trim().toLowerCase(); return /^(m|male|man|남|남성|남자)$/.test(v) ? 'male' : /^(f|female|woman|여|여성|여자)$/.test(v) ? 'female' : ''; }

/* ---------- destination formats, each read on the vendor's own help page 2026-12-31 ---------- */
var GENERIC = [['first', 'First Name'], ['last', 'Last Name'], ['email', 'Email'], ['phone', 'Phone'], ['dob', 'Date of Birth'], ['gender', 'Gender'], ['status', 'Status'], ['plan', 'Plan Name'], ['start', 'Start Date'], ['address', 'Address'], ['city', 'City'], ['state', 'State'], ['postal', 'Postal Code'], ['country', 'Country'], ['notes', 'Notes']];
var FORMATS = {
  generic: { label: 'Generic CSV (any software)', date: 'ymd', phone: 'intl', need: ['first', 'last', 'email'], extras: true, cols: GENERIC,
    note: 'Not a vendor template. Ask the new vendor for its import template, then match these columns to it.' },
  gymdesk: { label: 'Gymdesk', date: 'ymd', phone: 'intl', need: ['first', 'last'], extras: true, cols: GENERIC, url: 'https://docs.gymdesk.com/help/data-imports',
    note: 'Gymdesk lets you match your own column names during import, so this is the generic layout. Pick the same date format on its import screen. Its stated file limit is 20 MB.' },
  pushpress: { label: 'PushPress Core', date: 'ymd', phone: 'intl', need: ['first', 'last', 'email'], extras: false, uniqueEmail: true, url: 'https://help.pushpress.com/en/articles/19095645-how-to-export-your-member-list-from-your-old-software-for-pushpress-core',
    cols: [['first', 'First Name'], ['last', 'Last Name'], ['email', 'Email'], ['phone', 'Phone'], ['dob', 'Date of Birth'], ['plan', 'Plan Name'], ['start', 'Start Date']],
    note: 'PushPress asks for first name, last name and email, and for current active members only. Use the status filter below.' },
  wodguru: { label: 'WodGuru', date: 'ymd', phone: 'intl', need: ['first', 'last'], contact: true, extras: false, dropEmpty: true, gender: ['male', 'female', 'other'], url: 'https://help.wod.guru/en/article/1smk30',
    cols: [['first', 'first_name'], ['last', 'last_name'], ['email', 'email'], ['phone', 'phone'], ['gender', 'gender'], ['plan', 'pass_name'], ['dob', 'birthday'], ['address', 'address_1'], ['city', 'city'], ['postal', 'postal_code'], ['country', 'country']],
    note: 'WodGuru says pass_name must exactly match a membership you already created there, country must be the full name, and the file must be named after your subdomain. Its team runs the import.' },
  gymflow: { label: 'Gymflow', date: 'ymd', phone: 'local', need: ['first', 'last', 'email'], extras: false, uniqueEmail: true, url: 'https://support.gymflow.io/articles/2197836-user-import-guide',
    cols: [['email', 'Email'], ['first', 'First Name'], ['last', 'Last Name'], ['phone', 'Phone (local number)'], ['gender', 'Gender'], ['dob', 'Date of Birth'], ['address', 'Address Line 1'], ['city', 'City'], ['postal', 'Postcode']],
    note: 'Gymflow uses its own spreadsheet template: choose your region in cell C1 and paste these columns from row 5. Rows sharing an email are rejected.' },
  wodify: { label: 'Wodify', date: 'mdy', phone: 'intl', need: ['first', 'last', 'email', 'gender', 'dob', 'status'], extras: true, gender: ['Male', 'Female', null], status: true, url: 'https://help.wodify.com/hc/en-us/articles/225540507-Importing-Clients',
    cols: [['first', 'First Name'], ['last', 'Last Name'], ['email', 'Email'], ['gender', 'Gender'], ['dob', 'Date of Birth'], ['status', 'Client Status'], [null, 'Default Program'], [null, 'Default Location']],
    note: 'Copy these columns into the template you download inside Wodify (People > Clients > Import). Default Program and Default Location are left blank because they must match your own Wodify setup.' }
};

/* ---------- clean everything ---------- */
function nameKey(s) { return s.normalize('NFKD').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ''); }
/* o: {map, format, country, order('auto'|'mdy'|'dmy'), status, dupes('flag'|'merge'), extras, now} */
function clean(header, rows, o) {
  var f = FORMATS[o.format], now = o.now || new Date(), issues = [], used = {}, width = header.length;
  rows.forEach(function (r) { if (r.cells.length > width) width = r.cells.length; });
  var label = {}; FIELDS.forEach(function (x) { label[x[0]] = x[1]; }); label.full = 'Full name';
  function col(i) { return rows.map(function (r) { return r.cells[i] || ''; }); }
  function raw(r, k) { var i = o.map[k]; return i > -1 ? (r.cells[i] || '').replace(/\u00A0/g, ' ').trim() : ''; }
  Object.keys(o.map).forEach(function (k) { if (o.map[k] > -1) used[o.map[k]] = true; });

  var prof = {}, sensitive = [], extra = [];
  ['dob', 'start'].forEach(function (k) { if (o.map[k] > -1) prof[k] = dateProfile(col(o.map[k])); });
  for (var i = 0; i < width; i++) {
    var name = (header[i] || '').trim() || 'Column ' + (i + 1);
    if (isSensitive(name, col(i))) { sensitive.push(name); used[i] = true; Object.keys(o.map).forEach(function (k) { if (o.map[k] === i) { o = Object.assign({}, o, { map: Object.assign({}, o.map) }); o.map[k] = -1; } }); }
    else if (!used[i] && col(i).some(function (v) { return v.trim(); })) extra.push([i, name]);
  }

  var recs = [];
  rows.forEach(function (r) {
    if (o.status && raw(r, 'status') !== o.status) return;
    var m = { line: r.line, bad: false, x: extra.map(function (e) { return (r.cells[e[0]] || '').trim(); }) };
    var own = [];
    function flag(k, text, orig) { own.push({ line: r.line, field: label[k] || k, issue: text, orig: orig }); }
    FIELDS.forEach(function (x) { m[x[0]] = raw(r, x[0]).replace(/\s*[\r\n]+\s*/g, ' '); });
    if (o.map.full > -1 && m.full && !m.first && !m.last) { var s = splitName(m.full); m.first = s.first; m.last = s.last; if (s.issue) flag('full', s.issue, m.full); }
    ['first', 'last'].forEach(function (k) { if (/[\d@]/.test(m[k])) flag(k, 'Name contains digits or @', m[k]); });
    var e = checkEmail(raw(r, 'email')), p = checkPhone(raw(r, 'phone'), o.country, f.phone);
    m.email = e.v; m.phone = p.v;
    if (e.issue && (e.v || f.need.indexOf('email') < 0 && !f.contact)) flag('email', e.issue, raw(r, 'email'));
    if (p.issue && (p.v || o.map.phone > -1 && !f.contact)) flag('phone', p.issue, raw(r, 'phone'));
    if (f.contact && !m.email && !m.phone) flag('email', 'Needs an email or a phone', '');
    ['dob', 'start'].forEach(function (k) {
      if (o.map[k] < 0) return;
      var d = checkDate(raw(r, k), o.order === 'auto' ? prof[k].order : o.order, f.date, k === 'dob', now);
      m[k] = d.v; if (d.issue) flag(k, d.issue, raw(r, k));
    });
    if (f.gender && m.gender) {
      var g = genderWord(m.gender), w = g === 'male' ? f.gender[0] : g === 'female' ? f.gender[1] : f.gender[2];
      if (!g) flag('gender', w ? 'Gender set to "' + w + '"' : 'Gender must be Male or Female for this format', m.gender);
      if (w) m.gender = w;
    }
    if (f.status && m.status) {
      if (/^(in)?active$/i.test(m.status)) m.status = m.status[0].toUpperCase() + m.status.slice(1).toLowerCase();
      else flag('status', 'Status must be Active or Inactive for this format', m.status);
    }
    f.need.forEach(function (k) { if (!m[k]) flag(k, 'Missing ' + label[k].toLowerCase(), ''); });
    if (r.cells.length !== header.length && r.cells.slice(header.length).some(function (c) { return c.trim(); })) flag('row', 'Row has more cells than the header: a comma may have shifted it', '');
    m.issues = own; recs.push(m);
  });

  /* duplicates: same name plus same email, phone or birth date */
  var parent = recs.map(function (_, i) { return i; }), seen = new Map(), byEmail = new Map();
  function find(i) { while (parent[i] !== i) i = parent[i] = parent[parent[i]]; return i; }
  recs.forEach(function (m, i) {
    var n = nameKey(m.first + m.last);
    if (m.email) byEmail.set(m.email, (byEmail.get(m.email) || []).concat(i));
    if (!n) return;
    ['email', 'phone', 'dob'].forEach(function (k) {
      if (!m[k]) return;
      var key = n + '|' + k + '|' + m[k];
      if (seen.has(key)) { var a = find(seen.get(key)), b = find(i); parent[Math.max(a, b)] = Math.min(a, b); } else seen.set(key, i);
    });
  });
  var dupes = 0, out = [];
  recs.forEach(function (m, i) {
    var r = find(i);
    if (r === i) { out.push(m); return; }
    dupes++;
    var first = recs[r], diff = [];
    FIELDS.forEach(function (x) { var k = x[0]; if (k !== 'full' && m[k] && first[k] && m[k] !== first[k]) diff.push(x[1]); });
    extra.forEach(function (x, j) { if (m.x[j] && first.x[j] && m.x[j] !== first.x[j]) diff.push(x[1]); });
    var tail = diff.length ? ' (differs in: ' + diff.join(', ') + ')' : '';
    if (o.dupes === 'merge') {
      FIELDS.forEach(function (x) { if (!first[x[0]]) first[x[0]] = m[x[0]]; });
      extra.forEach(function (x, j) { if (!first.x[j]) first.x[j] = m.x[j]; });
      issues.push({ line: m.line, field: 'Row', issue: 'Merged into row ' + first.line + tail, orig: (m.first + ' ' + m.last).trim() });
    } else { m.issues.push({ line: m.line, field: 'Row', issue: 'Likely duplicate of row ' + first.line + tail, orig: (m.first + ' ' + m.last).trim() }); out.push(m); }
  });
  var shared = 0;
  byEmail.forEach(function (list, email) {
    var names = {}; list.forEach(function (i) { names[find(i)] = 1; });
    if (Object.keys(names).length < 2) return;
    list.forEach(function (i) { if (o.dupes === 'merge' && find(i) !== i) return; shared++; recs[i].issues.push({ line: recs[i].line, field: 'Email', issue: 'Email shared by different people (family?)' + (f.uniqueEmail ? ': this format needs one email per person' : ''), orig: email }); });
  });
  /* a blank filled by a merge is no longer missing */
  out.forEach(function (m) {
    m.issues = m.issues.filter(function (q) { var k = FIELDS.filter(function (x) { return label[x[0]] === q.field; })[0]; return !(/^(Missing|Needs)/.test(q.issue) && ((k && m[k[0]]) || (/^Needs/.test(q.issue) && m.phone))); });
    m.issues.forEach(function (q) { issues.push(q); });
  });
  issues.sort(function (a, b) { return a.line - b.line; });

  var cols = f.cols.slice(), inFormat = {}; cols.forEach(function (c) { inFormat[c[0]] = 1; });
  var left = GENERIC.filter(function (g) { return !inFormat[g[0]] && o.map[g[0]] > -1; });
  if (o.extras) cols = cols.concat(left);
  if (f.dropEmpty) cols = cols.filter(function (c) { return out.some(function (m) { return m[c[0]]; }); });
  else if (cols.length && f.cols === GENERIC) cols = cols.filter(function (c) { return f.need.indexOf(c[0]) > -1 || o.map[c[0]] > -1; });
  var head = cols.map(function (c) { return c[1]; }).concat(o.extras ? extra.map(function (e) { return e[1]; }) : []);
  var table = out.map(function (m) { return cols.map(function (c) { return c[0] ? m[c[0]] || '' : ''; }).concat(o.extras ? m.x : []); });
  return { head: head, table: table, issues: issues, read: recs.length, clean: out.filter(function (m) { return !m.issues.length; }).length, dupes: dupes, shared: shared, sensitive: sensitive,
    dropped: o.extras ? [] : left.map(function (g) { return g[1]; }).concat(extra.map(function (e) { return e[1]; })), dates: prof };
}

/* ---------- writing ---------- */
/* A spreadsheet runs cells that start with = + - @, so those get a leading apostrophe.
   Plain phone numbers (+15551234567) and plain numbers cannot run and stay importable. */
function safeCell(v) {
  v = String(v);
  if (/^\s*[=+\-@\t\r\n\uFF1D\uFF0B\uFF0D\uFF20]/.test(v) && !/^\+\d{7,15}$/.test(v) && !/^-?\d+(\.\d+)?$/.test(v)) v = "'" + v;
  return /[",;\r\n\t|]|^\s|\s$/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
}
function toCSV(head, table) { return [head].concat(table).map(function (r) { return r.map(safeCell).join(','); }).join('\r\n') + '\r\n'; }

var api = { decode: decode, parseCSV: parseCSV, findHeader: findHeader, autoMap: autoMap, clean: clean, toCSV: toCSV, safeCell: safeCell, checkEmail: checkEmail, checkPhone: checkPhone, checkDate: checkDate, dateProfile: dateProfile, splitName: splitName, FORMATS: FORMATS, FIELDS: FIELDS };
if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }

/* ---------- page ---------- */
var $ = function (id) { return document.getElementById(id); };
function el(tag, text, attrs) { var n = document.createElement(tag); if (text != null) n.textContent = text; for (var k in attrs || {}) n.setAttribute(k, attrs[k]); return n; }
function fill(node, kids) { node.textContent = ''; kids.forEach(function (k) { node.appendChild(k); }); }
var state = { bytes: null, name: '', rows: [], head: 0, result: null };
var MAX = 20 * 1024 * 1024;
function fail(msg) { $('k_error').textContent = msg; $('k_error').hidden = false; $('k_work').hidden = true; }

function load(bytes, name) {
  $('k_error').hidden = true;
  if (bytes[0] === 0x50 && bytes[1] === 0x4B || bytes[0] === 0xD0 && bytes[1] === 0xCF) return fail('This is an Excel workbook, not a CSV. Open it, choose File > Save As, pick "CSV UTF-8", then drop the new file here.');
  state.bytes = bytes; state.name = name; read(true);
}
function read(resetHeader) {
  var d = decode(state.bytes, $('k_enc').value), p = parseCSV(d.text);
  if (p.rows.length < 2) return fail('No member rows found. The file needs a header row and at least one member below it.');
  state.rows = p.rows;
  if (resetHeader) state.head = findHeader(p.rows);
  var delim = { ',': 'commas', ';': 'semicolons', '\t': 'tabs', '|': 'pipes' }[p.delimiter];
  $('k_file').textContent = state.name + ': read as ' + d.enc.toUpperCase() + ', separated by ' + delim + '.' + (p.unclosedQuote ? ' Warning: a quotation mark is never closed, so rows near the end may be glued together. Check the row count.' : '');
  fill($('k_head'), p.rows.slice(0, 10).map(function (r, i) { return el('option', 'Row ' + r.line + ': ' + r.cells.join(' | ').slice(0, 60), { value: i }); }));
  $('k_head').value = state.head;
  mapUI(); $('k_work').hidden = false;
}
function mapUI() {
  var header = state.rows[state.head].cells, sample = state.rows.slice(state.head + 1), guess = autoMap(header);
  fill($('k_map'), FIELDS.map(function (f) {
    var box = el('label', f[1]), sel = el('select', null, { 'data-field': f[0] }), hint = el('small', '');
    sel.appendChild(el('option', 'Not in my file', { value: -1 }));
    header.forEach(function (h, i) { sel.appendChild(el('option', h.trim() || 'Column ' + (i + 1), { value: i })); });
    sel.value = guess[f[0]];
    function show() { var i = +sel.value, s = i < 0 ? '' : (sample.map(function (r) { return (r.cells[i] || '').trim(); }).filter(Boolean)[0] || '(empty)'); hint.textContent = s ? 'e.g. ' + s.slice(0, 40) : ''; }
    sel.addEventListener('change', function () { show(); if (f[0] === 'status') statusUI(); run(); });
    show(); box.appendChild(sel); box.appendChild(hint); return box;
  }));
  statusUI(); run();
}
function getMap() { var m = {}; document.querySelectorAll('#k_map select').forEach(function (s) { m[s.dataset.field] = +s.value; }); return m; }
function statusUI() {
  var i = getMap().status, n = {};
  if (i > -1) state.rows.slice(state.head + 1).forEach(function (r) { var v = (r.cells[i] || '').replace(/\u00A0/g, ' ').trim(); if (v) n[v] = (n[v] || 0) + 1; });
  fill($('k_status'), [el('option', 'Everyone', { value: '' })].concat(Object.keys(n).slice(0, 30).map(function (v) { return el('option', 'Only "' + v + '" (' + n[v] + ')', { value: v }); })));
}
function run() {
  var fmt = $('k_format').value, f = FORMATS[fmt];
  var r = state.result = clean(state.rows[state.head].cells, state.rows.slice(state.head + 1), { map: getMap(), format: fmt, country: $('k_country').value, order: $('k_order').value, status: $('k_status').value, dupes: $('k_dupes').value, extras: $('k_extras').checked });
  $('k_note').textContent = f.note + ' ';
  if (f.url) $('k_note').appendChild(el('a', 'Vendor help page (read 2026-12-31)', { href: f.url, rel: 'nofollow noopener', target: '_blank' }));
  fill($('k_stats'), [['Members read', r.read], ['Rows with no issue', r.clean], ['Likely duplicates', r.dupes], ['Rows in clean file', r.table.length]].map(function (s) { var d = el('div'); d.appendChild(el('b', s[1].toLocaleString('en-US'))); d.appendChild(el('span', s[0])); return d; }));
  var msgs = [];
  if (r.sensitive.length) msgs.push('Left out for safety (looks like card, bank or password data): ' + r.sensitive.join(', ') + '. Card details should move directly between payment processors, never in a spreadsheet.');
  if (r.dropped.length) msgs.push('Not part of this format, so not in the clean file: ' + r.dropped.join(', ') + '. Tick "Keep my other columns" to include them.');
  ['dob', 'start'].forEach(function (k) {
    var p = r.dates[k]; if (!p) return; var ks = Object.keys(p.kinds), what = k === 'dob' ? 'Birth dates' : 'Start dates';
    if (ks.length > 1) msgs.push(what + ' use mixed formats: ' + ks.map(function (x) { return x + ' (' + p.kinds[x] + ')'; }).join(', ') + '.');
    if (p.unsure && !p.order && $('k_order').value === 'auto') msgs.push(what + ': ' + p.unsure + ' could be read either way, so they were left unchanged. Choose month first or day first above.');
  });
  fill($('k_msgs'), msgs.map(function (m) { return el('li', m); }));
  var groups = {}; r.issues.forEach(function (x) { var k = x.issue.replace(/ row \d+.*$/, ' another row'); groups[k] = (groups[k] || 0) + 1; });
  fill($('k_groups'), Object.keys(groups).sort(function (a, b) { return groups[b] - groups[a]; }).map(function (k) { return el('li', groups[k] + ' × ' + k); }));
  function table(node, head, rows) { var t = el('table'), h = el('tr'); head.forEach(function (c) { h.appendChild(el('th', c)); }); t.appendChild(h); rows.forEach(function (x) { var tr = el('tr'); x.forEach(function (c) { tr.appendChild(el('td', c)); }); t.appendChild(tr); }); fill(node, [t]); }
  table($('k_issues'), ['Row', 'Field', 'Issue', 'In your file'], r.issues.slice(0, 100).map(function (x) { return [x.line, x.field, x.issue, x.orig]; }));
  $('k_more').textContent = r.issues.length > 100 ? 'Showing 100 of ' + r.issues.length.toLocaleString('en-US') + '. The issue report has all of them.' : r.issues.length ? '' : 'No issues found.';
  table($('k_preview'), r.head, r.table.slice(0, 5));
}
function save(text, name, bom) {
  var url = URL.createObjectURL(new Blob([(bom ? '\uFEFF' : '') + text], { type: 'text/plain;charset=utf-8' })), a = el('a', '', { href: url, download: name });
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
}
function take(file) {
  if (!file) return;
  if (file.size > MAX) return fail('This file is over 20 MB. Split it and run the parts separately.');
  file.arrayBuffer().then(function (b) { load(new Uint8Array(b), file.name); });
}
$('k_input').addEventListener('change', function () { take(this.files[0]); this.value = ''; });
var drop = $('k_drop');
['dragover', 'dragleave', 'drop'].forEach(function (t) { drop.addEventListener(t, function (e) { e.preventDefault(); drop.classList.toggle('over', t === 'dragover'); if (t === 'drop') take(e.dataTransfer.files[0]); }); });
$('k_sample').addEventListener('click', function () { load(new TextEncoder().encode($('k_sampledata').textContent.trim()), 'sample.csv'); });
$('k_enc').addEventListener('change', function () { read(true); });
$('k_head').addEventListener('change', function () { state.head = +this.value; mapUI(); });
$('k_format').addEventListener('change', function () { $('k_extras').checked = FORMATS[this.value].extras; run(); });
['k_country', 'k_order', 'k_status', 'k_dupes', 'k_extras'].forEach(function (id) { $(id).addEventListener('change', run); });
$('k_dl').addEventListener('click', function () { save(toCSV(state.result.head, state.result.table), 'members-clean-' + $('k_format').value + '.csv', $('k_bom').checked); });
$('k_dlreport').addEventListener('click', function () { save(toCSV(['Row in original file', 'Field', 'Issue', 'Original value'], state.result.issues.map(function (x) { return [x.line, x.field, x.issue, x.orig]; })), 'members-issues.csv', true); });
$('k_dllist').addEventListener('click', function () { save('GYM SOFTWARE SWITCH CHECKLIST\r\n\r\n' + Array.prototype.map.call(document.querySelectorAll('#k_list li'), function (li) { return (li.querySelector('input').checked ? '[x] ' : '[ ] ') + li.textContent.replace(/\s+/g, ' ').trim(); }).join('\r\n') + '\r\n', 'switch-checklist.txt', true); });
})(this);
