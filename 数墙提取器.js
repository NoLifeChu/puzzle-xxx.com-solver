(function() {
    let paperGroup = document.querySelector('.pz-l-paper');
    let textGroup = document.querySelector('.pz-l-text-given');
    if (!paperGroup || !textGroup) {
        console.error("未找到新版数墙 SVG 图层！");
        return;
    }

    // 铁律 1：兼容 <path> 与 <g> 分块读取 d 字符串
    function getPathStrings(root, selector) {
        let res = [];
        root.querySelectorAll(selector).forEach(el => {
            if (el.tagName.toLowerCase() === 'path') {
                let d = el.getAttribute('d');
                if (d) res.push(d);
            } else {
                el.querySelectorAll('path').forEach(p => {
                    let d = p.getAttribute('d');
                    if (d) res.push(d);
                });
            }
        });
        return res.join(' ');
    }

    // 1. 提取 .pz-s-paper 中所有有效白纸方块中心点
    let paperD = getPathStrings(paperGroup, '.pz-s-paper');
    let regRect = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*h\s*([\d.-]+)\s*v\s*([\d.-]+)/g;
    let validCells = [];
    let m;
    while ((m = regRect.exec(paperD)) !== null) {
        let x = parseFloat(m[1]), y = parseFloat(m[2]);
        let w = parseFloat(m[3]), h = parseFloat(m[4]);
        validCells.push({ cx: x + w / 2, cy: y + h / 2 });
    }

    if (!validCells.length) {
        console.error("未解析到任何有效格子 (.pz-s-paper)！");
        return;
    }

    // 2. 聚类物理中心点，算出精确的行列网格坐标
    function cluster(values) {
        values.sort((a, b) => a - b);
        let res = [];
        values.forEach(v => {
            if (!res.some(existing => Math.abs(existing - v) < 5)) res.push(v);
        });
        return res.sort((a, b) => a - b);
    }

    let uniqueX = cluster(validCells.map(c => c.cx));
    let uniqueY = cluster(validCells.map(c => c.cy));
    let width = uniqueX.length;
    let height = uniqueY.length;

    function getIndex(val, arr) {
        let bestIdx = 0, minDiff = 999999;
        for (let i = 0; i < arr.length; i++) {
            let diff = Math.abs(val - arr[i]);
            if (diff < minDiff) { minDiff = diff; bestIdx = i; }
        }
        return bestIdx;
    }

    // 3. 默认全铺 null (None)，仅将 .pz-s-paper 覆盖到的有效格子置 0
    let grid = Array.from({length: height}, () => Array(width).fill(null));
    validCells.forEach(({ cx, cy }) => {
        grid[getIndex(cy, uniqueY)][getIndex(cx, uniqueX)] = 0;
    });

    // 4. 填入 .pz-l-text-given 中的数字线索
    textGroup.querySelectorAll('text').forEach(t => {
        let txt = t.textContent.trim();
        if (!/^\d+$/.test(txt)) return;
        let x = parseFloat(t.getAttribute('x'));
        let y = parseFloat(t.getAttribute('y'));
        grid[getIndex(y, uniqueY)][getIndex(x, uniqueX)] = parseInt(txt, 10);
    });

    let pyCode = `width = ${width}\n` +
                 `height = ${height}\n` +
                 `grid = ${JSON.stringify(grid).replace(/null/g, "None")}`;

    copy(pyCode);
    console.log(`%c✔ 新版数墙提取成功！包络尺寸: 宽 ${width} x 高 ${height} | 有效格数: ${validCells.length}`, "color: green; font-weight: bold;");
})();