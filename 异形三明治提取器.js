(function() {
    let container = document.querySelector('#game') || document.body;
    let cells = Array.from(container.querySelectorAll('.sudoku-cell-back .cell.selectable'));
    if (!cells.length) {
        cells = Array.from(container.querySelectorAll('.cell.selectable'));
    }
    if (!cells.length) {
        console.error("未找到三明治数独棋盘！");
        return;
    }

    // 1. 聚类棋盘格子中心坐标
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

    let maxCellX = uniqueX[size - 1] + 5;
    let minCellX = uniqueX[0] - 5;
    let maxCellY = uniqueY[size - 1] + 5;
    let minCellY = uniqueY[0] - 5;

    function getIndex(val, arr) {
        let bestIdx = 0, minDiff = 999999;
        for (let i = 0; i < arr.length; i++) {
            let diff = Math.abs(val - arr[i]);
            if (diff < minDiff) { minDiff = diff; bestIdx = i; }
        }
        return bestIdx;
    }

    // 2. 提取初始数字与元素矩阵
    let gridElements = Array.from({length: size}, () => Array(size).fill(null));
    let grid = Array.from({length: size}, () => Array(size).fill(0));

    function parseNum(txt) {
        txt = txt.trim();
        if (!txt) return 0;
        if (/^\d+$/.test(txt)) return parseInt(txt, 10);
        if (/^[A-Za-z]$/.test(txt)) return txt.toUpperCase().charCodeAt(0) - 55;
        return 0;
    }

    items.forEach(({el, cx, cy}) => {
        let r = getIndex(cy, uniqueY);
        let c = getIndex(cx, uniqueX);
        gridElements[r][c] = el;
        if (el.classList.contains('task')) {
            let numEl = el.querySelector('.number') || el;
            grid[r][c] = parseNum(numEl.innerText);
        }
    });

    // 3. 统一划分 regions（自动兼容异形黑边与标准 3x3）
    let hasBorders = cells.some(c =>
        c.classList.contains('bt') || c.classList.contains('bb') ||
        c.classList.contains('bl') || c.classList.contains('br')
    );

    let regions = Array.from({length: size}, () => Array(size).fill(-1));
    if (!hasBorders) {
        let box = Math.round(Math.sqrt(size));
        for (let r = 0; r < size; r++) {
            for (let c = 0; c < size; c++) {
                regions[r][c] = Math.floor(r / box) * box + Math.floor(c / box);
            }
        }
    } else {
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
                            regions[cr + 1][cc] = regionId; queue.push([cr + 1, cc]);
                        }
                    }
                    if (cr - 1 >= 0 && regions[cr - 1][cc] === -1) {
                        let next = gridElements[cr - 1][cc];
                        if (!curr.classList.contains('bt') && !next.classList.contains('bb')) {
                            regions[cr - 1][cc] = regionId; queue.push([cr - 1, cc]);
                        }
                    }
                    if (cc + 1 < size && regions[cr][cc + 1] === -1) {
                        let next = gridElements[cr][cc + 1];
                        if (!curr.classList.contains('br') && !next.classList.contains('bl')) {
                            regions[cr][cc + 1] = regionId; queue.push([cr, cc + 1]);
                        }
                    }
                    if (cc - 1 >= 0 && regions[cr][cc - 1] === -1) {
                        let next = gridElements[cr][cc - 1];
                        if (!curr.classList.contains('bl') && !next.classList.contains('br')) {
                            regions[cr][cc - 1] = regionId; queue.push([cr, cc - 1]);
                        }
                    }
                }
                regionId++;
            }
        }
    }

    // 4. 提取外围三明治和 (.sandwichTask)
    let row_task = Array(size).fill(null);
    let col_task = Array(size).fill(null);

    Array.from(container.querySelectorAll('.sandwichTask')).forEach(el => {
        let txt = el.innerText.trim();
        if (!/^\d+$/.test(txt)) return;
        let num = parseInt(txt, 10);

        let rect = el.getBoundingClientRect();
        let cx = rect.left + rect.width / 2;
        let cy = rect.top + rect.height / 2;

        if (cx > maxCellX || cx < minCellX) {
            let r = getIndex(cy, uniqueY);
            row_task[r] = num;
        } else if (cy > maxCellY || cy < minCellY) {
            let c = getIndex(cx, uniqueX);
            col_task[c] = num;
        }
    });

    let pyCode = `size = ${size}\n` +
                 `grid = ${JSON.stringify(grid)}\n` +
                 `regions = ${JSON.stringify(regions)}\n` +
                 `row_task = ${JSON.stringify(row_task).replace(/null/g, "None")}\n` +
                 `col_task = ${JSON.stringify(col_task).replace(/null/g, "None")}`;

    copy(pyCode);
    console.log(`%c✔ 三明治数独提取成功！尺寸: ${size}x${size}`, "color: green; font-weight: bold;");
    console.log("行要求:", row_task);
    console.log("列要求:", col_task);
})();