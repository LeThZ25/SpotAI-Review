"""Standalone UI controls shared by Web and exported reports."""
import html

THEME_HEAD = """<meta name="color-scheme" content="light dark"><script>try{const t=localStorage.getItem('spotai-theme');if(t==='light'||t==='dark')document.documentElement.dataset.theme=t;}catch{}</script>"""
THEME_BUTTON = '<button type="button" class="review-button" data-review-theme aria-label="Switch color theme">Light / Dark</button>'

STYLE = """
:root{color-scheme:light dark;--review-bg:light-dark(#f3f6fb,#090f1d);--review-surface:light-dark(#fff,#111d2f);--review-text:light-dark(#15243b,#f6f9ff);--review-muted:light-dark(#52647c,#b1c1d7);--review-line:light-dark(#ccd8e8,#34465f)}
:root[data-theme="light"]{color-scheme:light}
:root[data-theme="dark"]{color-scheme:dark}
@supports not (color:light-dark(white,black)){
  :root{--review-bg:#f3f6fb;--review-surface:#fff;--review-text:#15243b;--review-muted:#52647c;--review-line:#ccd8e8}
  @media(prefers-color-scheme:dark){:root:not([data-theme="light"]){--review-bg:#090f1d;--review-surface:#111d2f;--review-text:#f6f9ff;--review-muted:#b1c1d7;--review-line:#34465f}}
  :root[data-theme="dark"]{--review-bg:#090f1d;--review-surface:#111d2f;--review-text:#f6f9ff;--review-muted:#b1c1d7;--review-line:#34465f}
}
body{background:var(--review-bg);color:var(--review-text)}
.review-actions{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0}
.review-button{font:inherit;font-size:12px;cursor:pointer;border:1px solid var(--review-line);border-radius:8px;padding:7px 11px;background:var(--review-surface);color:var(--review-text);min-height:34px}
.review-button:focus-visible{outline:3px solid #818cf8;outline-offset:3px}
.review-status{font-size:12px;color:var(--review-muted)}
.badge,.tag{display:inline-flex!important;align-items:center;gap:5px;white-space:nowrap!important;overflow-wrap:normal!important;word-break:normal!important;flex-shrink:0}
.severity-mark{display:inline-block;width:18px;height:18px;flex:0 0 18px;vertical-align:middle}
header,th{background:var(--review-surface);color:var(--review-text)}
header .brand-text p{color:var(--review-muted)}
.card,.metric-card,.issue-item,table,.sidebar-card,input[type="text"],select,textarea:not(.code-editor),.ai-details{background:var(--review-surface);color:var(--review-text);border-color:var(--review-line)}
.card-title,.metric-val,.issue-body{color:var(--review-text)}
.issue-header,.mode-btn,.btn-secondary,.badge-sample,.guide-number{background:var(--review-surface);color:var(--review-text);border-color:var(--review-line)}
.issue-header:hover,.btn-secondary:hover:not(:disabled){background:var(--review-bg);color:var(--review-text)}
.drop-zone{background:var(--review-bg)}
.card .val,.card h4,td small,.metric-label,.filter-row label{color:var(--review-text)}
.ai-details pre{background:#0b1626;color:#e3eefa}
[hidden]{display:none!important}
"""

SCRIPT = r"""
function severityMark(level){
  const paths={
    LOW:'<path d="M5 12h3V9h3V6h3v8H5z"/>',
    MEDIUM:'<path d="m9 2 7 7-7 7-7-7z" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M8 5h2v5H8zm0 7h2v2H8z"/>',
    HIGH:'<path d="M5 2h8l3 7-3 7H5L2 9z" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M8 4h2v7H8zm0 8h2v2H8z"/>',
    CRITICAL:'<path d="m9 1 3 4 5 1-2 5 1 5-5-1-4 2-2-5-4-3 4-3z" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M8 5h2v5H8zm0 7h2v2H8z"/>'
  };
  return '<svg class="severity-mark" viewBox="0 0 18 18" aria-hidden="true" focusable="false" fill="currentColor">'+(paths[level]||paths.LOW)+'</svg>';
}
function reviewActions(code,name,full){
  if(!code)return '';
  const escape=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  return '<div class="review-actions" data-filename="'+escape(name)+'"><textarea hidden data-review-code>'+escape(code)+'</textarea>'+
    '<button type="button" class="review-button" data-review-copy>Copy code</button><button type="button" class="review-button" data-review-download>Download snippet</button>'+
    (full?'<textarea hidden data-review-full>'+escape(full)+'</textarea><button type="button" class="review-button" data-review-file>Download file preview</button>':'')+
    '<span class="review-status" role="status"></span></div>';
}
function downloadReviewCode(code,filename){
  const url=URL.createObjectURL(new Blob([code],{type:'text/plain;charset=utf-8'}));
  const link=document.createElement('a');link.href=url;link.download=filename;document.body.append(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
document.addEventListener('click',async event=>{
  const button=event.target.closest('button');if(!button)return;
  if(button.hasAttribute('data-review-theme')){
    const systemDark=matchMedia('(prefers-color-scheme: dark)').matches;
    const current=document.documentElement.dataset.theme||(systemDark?'dark':'light');
    const target=current==='dark'?'light':'dark';
    if(target===(systemDark?'dark':'light'))delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme=target;
    try{if(document.documentElement.dataset.theme)localStorage.setItem('spotai-theme',target);else localStorage.removeItem('spotai-theme');}catch{}
    return;
  }
  const group=button.closest('.review-actions');if(!group)return;
  const field=group.querySelector('[data-review-code]');if(!field)return;
  const status=group.querySelector('[role="status"]');
  if(button.hasAttribute('data-review-copy')){
    try{await navigator.clipboard.writeText(field.value);status.textContent='Copied';}
    catch{field.hidden=false;field.focus();field.select();status.textContent='Press Ctrl+C to copy';}
  }
  if(button.hasAttribute('data-review-download')||button.hasAttribute('data-review-file')){
    const full=button.hasAttribute('data-review-file');
    const name=(group.dataset.filename||'suggestion.txt').split(/[\\/]/).pop();
    downloadReviewCode(full?group.querySelector('[data-review-full]').value:field.value,full?name:'suggestion-'+name);
    status.textContent=full?'File preview downloaded. Review and test before use.':'Snippet downloaded';
  }
});
window.addEventListener('storage',event=>{
  if(event.key!=='spotai-theme')return;
  if(event.newValue==='light'||event.newValue==='dark')document.documentElement.dataset.theme=event.newValue;
  else delete document.documentElement.dataset.theme;
});
"""


def actions(code, filename, full=None):
    if not code:
        return ""
    escape = lambda value: html.escape(str(value), quote=True)
    return (
        f'<div class="review-actions" data-filename="{escape(filename)}">'
        f'<textarea hidden data-review-code>{escape(code)}</textarea>'
        '<button type="button" class="review-button" data-review-copy>Copy code</button>'
        '<button type="button" class="review-button" data-review-download>Download snippet</button>'
        + (f'<textarea hidden data-review-full>{escape(full)}</textarea>'
           '<button type="button" class="review-button" data-review-file>Download file preview</button>' if full else '')
        + '<span class="review-status" role="status"></span></div>'
    )
