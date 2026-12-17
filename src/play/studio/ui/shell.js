// the work shell's markup. A view passes its main content and its rail content; the shell decides
// nothing about what either is. The rail's open state is a data attribute, so opening and closing
// change that attribute in place and the main column does not get rebuilt.
function workShellHTML({ main, rail, open, railWidth = null }) {
  const width = railWidth ? ` style="--rail-w: ${railWidth}px"` : "";
  return `<div class="wshell" data-rail="${open ? "open" : "closed"}"${width}>`
    + `<div class="wmain">${main}</div>`
    + `<div class="wrail"><div class="wrail-inner">${rail}</div></div></div>`;
}

// a rail's title row, with its close control. The close control sets the open attribute off through its own handler.
function railHeadHTML(title, closeAttrs) {
  return `<div class="rail-head"><span>${esc(title)}</span>`
    + `<button class="ico ico-s" ${closeAttrs} title="close">${iconFor("closeRail")}</button></div>`;
}
