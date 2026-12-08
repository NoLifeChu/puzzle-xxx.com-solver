(function() {
    let container = document.querySelector('.sudoku-cell-back') || document.querySelector('#game');
    let cells = Array.from(container.querySelectorAll('.cell.selectable'));
    if (!cells.length) {
        console.error("未找到连续数独棋盘！");
        return;
    }

    // 1. 聚类所有格子中心坐标
    let items = cells.map(el => {
        let rect = el.getBoundingClientRect();
        return { el: el, cx: rect.left + rect.width / 2, cy: rect.top + rect.height / 2 };
    });

    function cluster(values) {
        values.sort((a, b) => a - b);
        let res = [];
        values.forEach(v => {
            if (!res.some(existing => Math.abs(existing - v) < 5)) res.push(v);
        });
        return res.sort((a, b) => a - b);
    }

    let uniqueY = cluster(items.map(it => it.cy));
    let uniqueX = cluster(items.map(it => it.cx));
    let size = uniqueY.length;

    function getIndex(val, arr) {
        let bestIdx = 0, minDiff = 999999;
        for (let i = 0; i < arr.length; i++) {
            let diff = Math.abs(val - arr[i]);
            if (diff < minDiff) { minDiff = diff; bestIdx = i; }
        }
        return bestIdx;
    }

    function getMidIndex(val, arr) {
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
        if (!txt) return 0;
        if (/^\d+$/.test(txt)) return parseInt(txt, 10);
        if (/^[A-Za-z]$/.test(txt)) return txt.toUpperCase().charCodeAt(0) - 55;
        return 0;
    }

    items.forEach(({el, cx, cy}) => {
        if (el.classList.contains('task')) {
            let r = getIndex(cy, uniqueY);
            let c = getIndex(cx, uniqueX);
            let numEl = el.querySelector('.number') || el;
            grid[r][c] = parseNum(numEl.innerText);
        }
    });

    // 3. 提取所有黑圆点相邻关系 ((r1, c1), (r2, c2))
    let dots = [];
    Array.from(container.querySelectorAll('.condition')).forEach(el => {
        let rect = el.getBoundingClientRect();
        let cx = rect.left + rect.width / 2;
        let cy = rect.top + rect.height / 2;

        if (el.classList.contains('condition-right') || el.classList.contains('condition-left')) {
            let r = getIndex(cy, uniqueY), c = getMidIndex(cx, uniqueX);
            dots.push(`((${r}, ${c}), (${r}, ${c + 1}))`);
        } else if (el.classList.contains('condition-down') || el.classList.contains('condition-up')) {
            let r = getMidIndex(cy, uniqueY), c = getIndex(cx, uniqueX);
            dots.push(`((${r}, ${c}), (${r + 1}, ${c}))`);
        }
    });

    let pyCode = `size = ${size}\n` +
                 `grid = ${JSON.stringify(grid)}\n` +
                 `dots = [${dots.join(', ')}]`;

    copy(pyCode);
    console.log(`%c✔ 连续数独提取成功！尺寸: ${size}x${size} | 共 ${dots.length} 个连续圆点`, "color: green; font-weight: bold;");
})();