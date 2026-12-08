(function() {
    let container = document.querySelector('#game') || document.body;
    let cells = Array.from(container.querySelectorAll('.cell.selectable'));
    if (!cells.length) {
        console.error("未找到杀手数独棋盘！");
        return;
    }

    // 1. 物理中心点聚类出 9x9 格子坐标
    let items = cells.map(el => {
        let rect = el.getBoundingClientRect();
        return {
            el: el,
            rect: rect,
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

    let gridElements = Array.from({length: size}, () => Array(size).fill(null));
    items.forEach(it => {
        let r = getIndex(it.cy, uniqueY);
        let c = getIndex(it.cx, uniqueX);
        gridElements[r][c] = it.el;
    });

    // 2. 检测是否为 X 数独（主副对角线）
    let has_x = cells.some(c => c.classList.contains('x'));

    // 3. 统一划分 regions（有黑边就 BFS，无黑边就按标准 3x3）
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

    // 4. 提取笼子归属 (.killer.cageN)
    let cageMap = new Map(); // cageName -> { coords: [], sum: 0 }
    let cellToCage = Array.from({length: size}, () => Array(size).fill(null));

    Array.from(container.querySelectorAll('.killer')).forEach(el => {
        let cageCls = Array.from(el.classList).find(cls => /^cage\d+$/.test(cls));
        if (!cageCls) return;

        let rect = el.getBoundingClientRect();
        let r = getIndex(rect.top + rect.height / 2, uniqueY);
        let c = getIndex(rect.left + rect.width / 2, uniqueX);

        if (!cageMap.has(cageCls)) cageMap.set(cageCls, { coords: [], sum: 0 });
        let entry = cageMap.get(cageCls);
        if (!entry.coords.some(p => p[0] === r && p[1] === c)) {
            entry.coords.push([r, c]);
        }
        cellToCage[r][c] = cageCls;
    });

    // 5. 提取笼子总和数字（排除 .cell 内部的用户输入/草稿，仅找独立数字标签）
    Array.from(container.querySelectorAll('div, span')).forEach(el => {
        if (el.children.length > 0 || el.closest('.cell')) return;
        let txt = el.innerText.trim();
        if (!/^\d+$/.test(txt)) return;

        let rect = el.getBoundingClientRect();
        if (rect.width === 0 || rect.height === 0) return;

        let r = getIndex(rect.top + rect.height / 2, uniqueY);
        let c = getIndex(rect.left + rect.width / 2, uniqueX);
        let cageCls = cellToCage[r][c];
        if (cageCls && cageMap.has(cageCls)) {
            cageMap.get(cageCls).sum = parseInt(txt, 10);
        }
    });

    let cages = Array.from(cageMap.values()).map(entry => {
        let coordsStr = entry.coords.map(([r, c]) => `(${r}, ${c})`).join(', ');
        return `(${entry.sum}, [${coordsStr}])`;
    });

    let pyCode = `size = ${size}\n` +
                 `has_x = ${has_x ? "True" : "False"}\n` +
                 `regions = ${JSON.stringify(regions)}\n` +
                 `cages = [\n    ${cages.join(',\n    ')}\n]`;

    copy(pyCode);
    console.log(`%c✔ 杀手数独提取成功！尺寸: ${size}x${size} | X对角线: ${has_x} | 异形区域: ${hasBorders} | 共 ${cages.length} 个笼子`, "color: green; font-weight: bold;");
})();