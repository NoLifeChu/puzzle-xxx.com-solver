(function() {
    let cells = Array.from(document.querySelectorAll('.sudoku-cell-back .cell.selectable'));
    if (!cells.length) {
        cells = Array.from(document.querySelectorAll('div[tabindex="-1"].cell.selectable'));
    }
    if (!cells.length) {
        console.error("未找到异形数独棋盘格子！");
        return;
    }

    // 1. 物理中心点聚类 (防止带粗边框导致 top/left 偏差 1~2px)
    let items = cells.map(el => {
        let rect = el.getBoundingClientRect();
        return {
            el: el,
            cx: rect.left + rect.width / 2,
            cy: rect.top + rect.height / 2
        };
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

    // 2. 构建元素矩阵与初始数字矩阵
    let gridElements = Array.from({length: size}, () => Array(size).fill(null));
    let grid = Array.from({length: size}, () => Array(size).fill(0));

    function parseNum(txt) {
        txt = txt.trim();
        if (!txt) return 0;
        if (/^\d+$/.test(txt)) return parseInt(txt, 10);
        if (/^[A-Za-z]$/.test(txt)) return txt.toUpperCase().charCodeAt(0) - 55; // 'A'->10, 'B'->11
        return 0;
    }

    items.forEach(({el, cx, cy}) => {
        let r = getIndex(cy, uniqueY);
        let c = getIndex(cx, uniqueX);
        gridElements[r][c] = el;

        // 仅提取带有 task 类的初始线索，无视草稿候选数
        if (el.classList.contains('task')) {
            let numEl = el.querySelector('.number') || el;
            grid[r][c] = parseNum(numEl.innerText);
        }
    });

    // 3. BFS 泛洪划分不规则区域 (根据 bt/bb/bl/br 黑边)
    let regions = Array.from({length: size}, () => Array(size).fill(-1));
    let regionId = 0;

    for (let r = 0; r < size; r++) {
        for (let c = 0; c < size; c++) {
            if (regions[r][c] !== -1) continue;
            let queue = [[r, c]];
            regions[r][c] = regionId;

            while (queue.length > 0) {
                let [cr, cc] = queue.shift();
                let curr = gridElements[cr][cc];

                if (cr + 1 < size && regions[cr + 1][cc] === -1) {
                    let next = gridElements[cr + 1][cc];
                    if (!curr.classList.contains('bb') && !next.classList.contains('bt')) {
                        regions[cr + 1][cc] = regionId;
                        queue.push([cr + 1, cc]);
                    }
                }
                if (cr - 1 >= 0 && regions[cr - 1][cc] === -1) {
                    let next = gridElements[cr - 1][cc];
                    if (!curr.classList.contains('bt') && !next.classList.contains('bb')) {
                        regions[cr - 1][cc] = regionId;
                        queue.push([cr - 1, cc]);
                    }
                }
                if (cc + 1 < size && regions[cr][cc + 1] === -1) {
                    let next = gridElements[cr][cc + 1];
                    if (!curr.classList.contains('br') && !next.classList.contains('bl')) {
                        regions[cr][cc + 1] = regionId;
                        queue.push([cr, cc + 1]);
                    }
                }
                if (cc - 1 >= 0 && regions[cr][cc - 1] === -1) {
                    let next = gridElements[cr][cc - 1];
                    if (!curr.classList.contains('bl') && !next.classList.contains('br')) {
                        regions[cr][cc - 1] = regionId;
                        queue.push([cr, cc - 1]);
                    }
                }
            }
            regionId++;
        }
    }

    let pyCode = `size = ${size}\n` +
                 `grid = ${JSON.stringify(grid)}\n` +
                 `regions = ${JSON.stringify(regions)}`;

    copy(pyCode);
    console.log(`%c✔ 异形数独提取成功！尺寸: ${size}x${size} | 共 ${regionId} 个区域`, "color: green; font-weight: bold;");
})();