(function() {
    let textEls = Array.from(document.querySelectorAll('.pz-l-text-given text'));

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

    // 1. 从 pz-l-grid 获取所有格子的精确中心坐标
    let rawX = [], rawY = [];
    let regCell = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*h\s*([\d.-]+)\s*v\s*([\d.-]+)/g;
    getPathStrings('.pz-l-grid').forEach(d => {
        let m;
        while ((m = regCell.exec(d)) !== null) {
            let x = parseFloat(m[1]), y = parseFloat(m[2]), w = parseFloat(m[3]), h = parseFloat(m[4]);
            if (w > 15) rawX.push(x + w / 2);
            if (h > 15) rawY.push(y + h / 2);
        }
    });

    function cluster(values) {
        values.sort((a, b) => a - b);
        let res = [];
        values.forEach(v => {
            if (!res.some(existing => Math.abs(existing - v) < 5)) res.push(v);
        });
        return res.sort((a, b) => a - b);
    }

    let colCenters = cluster(rawX);
    let rowCenters = cluster(rawY);
    let size = rowCenters.length;

    function getNearest(val, arr) {
        let bestIdx = 0, minDiff = 999999;
        for (let i = 0; i < arr.length; i++) {
            let diff = Math.abs(val - arr[i]);
            if (diff < minDiff) { minDiff = diff; bestIdx = i; }
        }
        return bestIdx;
    }

    function getMidNearest(val, arr) {
        let bestIdx = 0, minDiff = 999999;
        for (let i = 0; i < arr.length - 1; i++) {
            let mid = (arr[i] + arr[i + 1]) / 2;
            let diff = Math.abs(val - mid);
            if (diff < minDiff) { minDiff = diff; bestIdx = i; }
        }
        return bestIdx;
    }

    // 2. 提取初始数字 (自动转换 A->10, B->11)
    let grid = Array.from({length: size}, () => Array(size).fill(0));
    function parseNum(txt) {
        txt = txt.trim();
        if (/^\d+$/.test(txt)) return parseInt(txt, 10);
        if (/^[A-Za-z]$/.test(txt)) return txt.toUpperCase().charCodeAt(0) - 55;
        return 0;
    }

    textEls.forEach(t => {
        let num = parseNum(t.textContent);
        if (!num) return;
        let x = parseFloat(t.getAttribute('x')), y = parseFloat(t.getAttribute('y'));
        grid[getNearest(y, rowCenters)][getNearest(x, colCenters)] = num;
    });

    // 3. 解析 .pz-s-dot 连续圆点
    let dots = [];
    let regDot = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*a\s*([\d.-]+)/g;
    getPathStrings('.pz-l-glyph-given .pz-s-dot').forEach(d => {
        let m;
        while ((m = regDot.exec(d)) !== null) {
            let cx = parseFloat(m[1]) + parseFloat(m[3]);
            let cy = parseFloat(m[2]);

            let minDx = Math.min(...colCenters.map(v => Math.abs(cx - v)));
            let minDy = Math.min(...rowCenters.map(v => Math.abs(cy - v)));

            if (minDx > minDy) {
                // 左右相邻
                let r = getNearest(cy, rowCenters), c = getMidNearest(cx, colCenters);
                dots.push(`((${r}, ${c}), (${r}, ${c + 1}))`);
            } else {
                // 上下相邻
                let r = getMidNearest(cy, rowCenters), c = getNearest(cx, colCenters);
                dots.push(`((${r}, ${c}), (${r + 1}, ${c}))`);
            }
        }
    });

    let pyCode = `size = ${size}\n` +
                 `grid = ${JSON.stringify(grid)}\n` +
                 `dots = [${dots.join(', ')}]`;

    copy(pyCode);
    console.log(`%c✔ 新版连续数独提取成功！尺寸: ${size}x${size} | 共 ${dots.length} 个连续圆点`, "color: green; font-weight: bold;");
})();