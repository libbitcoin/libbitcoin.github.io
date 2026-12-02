// Opens community server request links in a panel, JSON pretty-printed.
(function () {
  var HOSTS = /^https:\/\/(carmine|wormer)\.libbitcoin\.net:\d+\//;
  var LIMIT = 1000000;

  var style = document.createElement('style');
  style.textContent =
    '.view-dialog { width: min(1100px, calc(100vw - 32px)); max-height: calc(100vh - 32px); padding: 0;' +
    ' border: 1px solid var(--rule); border-radius: 8px; background: var(--surface); color: var(--ink);' +
    ' box-shadow: var(--shadow); }' +
    '.view-dialog::backdrop { background: rgba(0, 0, 0, .5); }' +
    '.view-dialog .view-head { display: flex; gap: 12px; align-items: center; padding: 10px 14px;' +
    ' border-bottom: 1px solid var(--rule); font-size: 13px; }' +
    '.view-dialog .view-url { flex: 1; min-width: 0; overflow-wrap: anywhere; color: var(--ink-2);' +
    ' font-family: ui-monospace, "SF Mono", "Cascadia Mono", Menlo, Consolas, monospace; }' +
    '.view-dialog .view-head [hidden] { display: none; }' +
    '.view-dialog .view-head a, .view-dialog .view-head button { flex: none; color: var(--accent);' +
    ' background: none; border: 1px solid var(--rule); border-radius: 4px; padding: 3px 9px;' +
    ' font: inherit; cursor: pointer; text-decoration: none; }' +
    '.view-dialog .view-note { padding: 6px 14px; font-size: 12px; color: var(--ink-3);' +
    ' border-bottom: 1px solid var(--rule-soft); }' +
    '.view-dialog .view-note:empty { display: none; }' +
    '.view-dialog pre { margin: 0; padding: 14px; max-height: calc(100vh - 140px); overflow: auto;' +
    ' background: var(--paper); font-size: 12.5px; line-height: 1.5; white-space: pre-wrap;' +
    ' overflow-wrap: anywhere; }' +
    '.view-dialog pre code { background: none; padding: 0; }';
  document.head.appendChild(style);

  var dialog = document.createElement('dialog');
  dialog.className = 'view-dialog';
  dialog.innerHTML =
    '<div class="view-head"><span class="view-url"></span>' +
    '<button type="button" class="view-copy">Copy</button>' +
    '<a class="view-text" target="_blank" rel="noopener" hidden>Text</a>' +
    '<a class="view-raw" target="_blank" rel="noopener">Raw</a>' +
    '<button type="button" class="view-close">Close</button></div>' +
    '<div class="view-note"></div><pre><code></code></pre>';
  document.body.appendChild(dialog);

  var url = dialog.querySelector('.view-url');
  var raw = dialog.querySelector('.view-raw');
  var text = dialog.querySelector('.view-text');
  var note = dialog.querySelector('.view-note');
  var code = dialog.querySelector('code');
  var controller = null;

  dialog.querySelector('.view-close').addEventListener('click', function () { dialog.close(); });
  dialog.querySelector('.view-copy').addEventListener('click', function () {
    if (navigator.clipboard) navigator.clipboard.writeText(code.textContent);
  });
  dialog.addEventListener('click', function (event) { if (event.target === dialog) dialog.close(); });
  dialog.addEventListener('close', function () { if (controller) controller.abort(); });

  function show(text, json, status) {
    var cut = text.length > LIMIT;
    note.textContent = (status ? status + '. ' : '') +
      (cut ? 'Showing the first ' + LIMIT.toLocaleString() + ' of ' + text.length.toLocaleString() +
      ' characters; Raw has all of it.' : '');
    code.className = json && !cut ? 'language-json' : '';
    code.textContent = cut ? text.slice(0, LIMIT) : text;
    if (json && !cut && window.hljs) window.hljs.highlightElement(code);
  }

  // The text query of the link, where its method lists a text format.
  function textOf(link) {
    var row = link.closest('tr');
    var method = row && row.querySelector('a[href^="#"]');
    var node = method && document.getElementById(method.getAttribute('href').slice(1));
    while (node && (node = node.nextElementSibling) && !/^H[23]$/.test(node.tagName)) {
      var line = node.textContent;
      if (/^Formats:/.test(line))
        return /\btext\b/.test(line) && /format=json/.test(link.href) ?
          link.href.replace('format=json', 'format=text') : null;
      if (/^Extensions:/.test(line))
        return /\.hex\b/.test(line) && /\.json(\?|$)/.test(link.href) ?
          link.href.replace(/\.json(\?|$)/, '.hex$1') : null;
    }
    return null;
  }

  function open(href, alternate) {
    text.hidden = !alternate;
    if (alternate) text.href = alternate;
    if (controller) controller.abort();
    controller = new AbortController();
    url.textContent = href;
    raw.href = href;
    note.textContent = 'Loading...';
    code.className = '';
    code.textContent = '';
    if (!dialog.open) dialog.showModal();

    fetch(href, { signal: controller.signal }).then(function (response) {
      var type = response.headers.get('content-type') || '';
      var status = response.ok ? '' : response.status + ' ' + response.statusText;
      return response.text().then(function (text) {
        if (type.indexOf('json') >= 0) {
          try { return show(JSON.stringify(JSON.parse(text), null, 2), true, status); }
          catch (error) {}
        }
        show(text, false, status);
      });
    }).catch(function (error) {
      if (error.name === 'AbortError') return;
      note.textContent = 'Request failed: ' + error.message + '. Raw opens it directly.';
    });
  }

  // The link is in a table of the Paths section.
  function inPaths(link) {
    var node = link.closest('table');
    if (node && node.parentElement.classList.contains('scroller')) node = node.parentElement;
    while (node && node.tagName !== 'H2') node = node.previousElementSibling;
    return !!node && node.id === '1-paths';
  }

  document.addEventListener('click', function (event) {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey ||
      event.shiftKey || event.altKey) return;
    var link = event.target.closest && event.target.closest('a[href]');
    if (!link || !HOSTS.test(link.href) || !inPaths(link)) return;
    event.preventDefault();
    open(link.href, textOf(link));
  });
})();
