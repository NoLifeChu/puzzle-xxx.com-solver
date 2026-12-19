(function() {
    let paperEl = document.querySelector('.pz-l-paper');
    if (!paperEl) {
        console.error("未找到新版帐篷 SVG 图层！");
        return;
    }

    function getPathStrings(selector) {
        let res = [];
        document.querySelectorAll(selector).forEach(el => {
            if (el.tagName.toLowerCase() === 'path') {
                res.push(el.getAttribute('d') || '');
            } else {
                el.querySelectorAll('path').forEach(p => res.push(p.getAttribute('d') || ''));
            }
        });
        return res;
    }

    // 1. 提取外围 col_task 与 row_task (自动过滤 *-cnt 计数辅字)
    function extractDock(selector, attr) {
        let els = Array.from(document.querySelectorAll(selector)).filter(el =>
            !Array.from(el.classList).some(cls => cls.endsWith('-cnt'))
        );
        els.sort((a, b) => parseFloat(a.getAttribute(attr)) - parseFloat(b.getAttribute(attr)));
        return els.map(el => ({
            pos: parseFloat(el.getAttribute(attr)),
            val: parseInt(el.textContent.trim(), 10)
        })).filter(it => !isNaN(it.val));
    }

    let colItems = extractDock('.pz-l-dock-top text', 'x');
    let rowItems = extractDock('.pz-l-dock-side text', 'y');
    let col_task = colItems.map(it => it.val);
    let row_task = rowItems.map(it => it.val);

    let step = colItems.length >= 2 ? (colItems[1].pos - colItems[0].pos) : (rowItems[1].pos - rowItems[0].pos);
    let bbox = paperEl.getBBox();
    let width = col_task.length || Math.round(bbox.width / step);
    let height = row_task.length || Math.round(bbox.height / step);
    let originX = bbox.x + (bbox.width - width * step) / 2;
    let originY = bbox.y + (bbox.height - height * step) / 2;

    // 2. 提取树干中心 (.pz-s-tn-trunk) 并填入 grid 与 tree_coords
    let grid = Array.from({length: height}, () => Array(width).fill(0));
    let tree_coords = [];

    getPathStrings('.pz-l-glyph-given .pz-s-tn-trunk').forEach(d => {
        let reg = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*h\s*([\d.-]+)\s*v\s*([\d.-]+)/g;
        let m;
        while ((m = reg.exec(d)) !== null) {
            let cx = parseFloat(m[1]) + parseFloat(m[3]) / 2;
            let cy = parseFloat(m[2]) + parseFloat(m[4]) / 2;
            let c = Math.floor((cx - originX) / step);
            let r = Math.floor((cy - originY) / step);
            if (r >= 0 && r < height && c >= 0 && c < width && grid[r][c] === 0) {
                grid[r][c] = 1;
                tree_coords.push([r, c]);
            }
        }
    });

    tree_coords.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    let pyTrees = tree_coords.map(([r, c]) => `(${r}, ${c})`).join(', ');

    let pyCode = `size = ${width}\n` +
                 `row_task = ${JSON.stringify(row_task)}\n` +
                 `col_task = ${JSON.stringify(col_task)}\n` +
                 `grid = ${JSON.stringify(grid)}\n` +
                 `tree_coords = [${pyTrees}]`;

    copy(pyCode);
    console.log(`%c✔ 新版帐篷提取成功！尺寸: ${width}x${height} | 共 ${tree_coords.length} 棵树`, "color: green; font-weight: bold;");
})();