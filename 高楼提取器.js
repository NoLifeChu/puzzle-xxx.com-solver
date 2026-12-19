(function() {
    let gridEl = document.querySelector('.pz-l-grid');
    let textEls = Array.from(document.querySelectorAll('.pz-l-text-given text'));

    if (!gridEl) {
        console.error("未找到高楼 .pz-l-grid 图层！");
        return;
    }

    // 1. 解析 pz-l-grid 中的所有主方格 (过滤掉 2px 阴影条，只保留大正方形)
    let gridPath = Array.from(gridEl.querySelectorAll('path')).map(p => p.getAttribute('d') || '').join(' ');
    let regCell = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*h\s*([\d.-]+)\s*v\s*([\d.-]+)/g;
    let rawX = [], rawY = [];
    let m;

    while ((m = regCell.exec(gridPath)) !== null) {
        let x = parseFloat(m[1]), y = parseFloat(m[2]);
        let w = parseFloat(m[3]), h = parseFloat(m[4]);
        if (w > 15) rawX.push(x + w / 2);
        if (h > 15) rawY.push(y + h / 2);
    }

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
    let step = colCenters[1] - colCenters[0];

    function getNearest(val, arr) {
        let bestIdx = 0, minDiff = 999999;
        for (let i = 0; i < arr.length; i++) {
            let diff = Math.abs(val - arr[i]);
            if (diff < minDiff) { minDiff = diff; bestIdx = i; }
        }
        return bestIdx;
    }

    // 2. 初始化数据结构
    let row_task = Array.from({length: size}, () => [0, 0]);
    let col_task = Array.from({length: size}, () => [0, 0]);
    let grid = Array.from({length: size}, () => Array(size).fill(0));

    // 3. 分离外围线索 (pz-t-clue) 与 内部数字 (pz-t-given)
    textEls.forEach(t => {
        let num = parseInt(t.textContent.trim(), 10);
        if (isNaN(num)) return;

        let x = parseFloat(t.getAttribute('x'));
        let y = parseFloat(t.getAttribute('y'));

        if (t.classList.contains('pz-t-given')) {
            let r = getNearest(y, rowCenters);
            let c = getNearest(x, colCenters);
            grid[r][c] = num;
        } else if (t.classList.contains('pz-t-clue')) {
            if (x < colCenters[0] - step * 0.45) {
                row_task[getNearest(y, rowCenters)][0] = num; // 左侧
            } else if (x > colCenters[size - 1] + step * 0.45) {
                row_task[getNearest(y, rowCenters)][1] = num; // 右侧
            } else if (y < rowCenters[0] - step * 0.45) {
                col_task[getNearest(x, colCenters)][0] = num; // 顶部
            } else if (y > rowCenters[size - 1] + step * 0.45) {
                col_task[getNearest(x, colCenters)][1] = num; // 底部
            }
        }
    });

    // 4. 组装完全符合旧版格式的 Python 代码
    let pyRow = `[${row_task.map(p => `(${p[0]}, ${p[1]})`).join(', ')}]`;
    let pyCol = `[${col_task.map(p => `(${p[0]}, ${p[1]})`).join(', ')}]`;

    let pyCode = `row_task = ${pyRow}\n` +
                 `col_task = ${pyCol}\n` +
                 `grid = ${JSON.stringify(grid)}\n` +
                 `size = len(row_task)`;

    copy(pyCode);
    console.log(`%c✔ 新版高楼提取成功！尺寸: ${size}x${size}`, "color: green; font-weight: bold;");
})();