# 22: Viewer, page width, edge filter

- Clicking the open file in the viewer closes it (not while selecting text). The backdrop and Escape still close it.
- Pages are drawn at the width of their column, up to 760px. Height follows each page's proportions.
  PDFs are drawn with pdf.js (loaded from cdnjs, like cytoscape) instead of the browser's PDF frame, so the pages can be sized.
  Images in the pages list and the viewer have the same 760px maximum.
- In panes mode, a picked node filters the edges to those that touch it. The header shows "shown of total".
