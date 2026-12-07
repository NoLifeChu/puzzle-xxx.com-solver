(function() {
    let cells = Array.from(document.querySelectorAll('.shikaku-cell-back .cell.selectable, .cell.selectable'));
    if (!cells.length) {
        console.error("未找到数方格子元素！");
        return;
    }

    // 1. 物理像素提取函数 (兼容缩放与各种定位)
    function getPx(el, prop) {
        let val = el.style[prop];
        if (val && val.includes('px')) return parseFloat(val);
        return el.getBoundingClientRect()[prop === 'top' ? 'top' : 'left'];
    }

    // 2. 分别聚类提取行 Y 坐标（高）与列 X 坐标（宽），5px 容差防抖
    function cluster(values) {
        values.sort((a, b) => a - b);
        let res = [];
        values.forEach(v => {
            if (!res.some(existing => Math.abs(existing - v) < 5)) {
                res.push(v);
            }
        });
        return res.sort((a, b) => a - b);
    }

    let allY = cells.map(c => getPx(c, 'top'));
    let allX = cells.map(c => getPx(c, 'left'));

    let uniqueY = cluster(allY);
    let uniqueX = cluster(allX);

    let height = uniqueY.length;
    let width = uniqueX.length;

    function getIndex(val, arr) {
        let bestIdx = 0, minDiff = 999999;
        for (let i = 0; i < arr.length; i++) {
            let diff = Math.abs(val - arr[i]);
            if (diff < minDiff) {
                minDiff = diff;
                bestIdx = i;
            }
        }
        return bestIdx;
    }

    // 3. 构造长方形二维矩阵 (未给出的空格存为 None)
    let grid = Array.from({length: height}, () => Array(width).fill(null));

    cells.forEach(c => {
        let y_px = getPx(c, 'top');
        let x_px = getPx(c, 'left');

        let r = getIndex(y_px, uniqueY);
        let col = getIndex(x_px, uniqueX);

        let txt = c.innerText.trim();
        if (txt !== "" && !isNaN(txt)) {
            grid[r][col] = parseInt(txt);
        } else {
            grid[r][col] = null;
        }
    });

    // 4. 组装 Python 代码并复制
    let pyCode = `width = ${width}\n` +
                 `height = ${height}\n` +
                 `grid = ${JSON.stringify(grid).replace(/null/g, "None")}`;

    copy(pyCode);

    console.log(`%c✔ 数方数据提取成功！尺寸: 宽 ${width} x 高 ${height}`, "color: green; font-size: 14px; font-weight: bold;");
    console.log("前两行预览:", grid.slice(0, 2));
    console.log("数据已自动复制到剪贴板，直接在 Python 里 Ctrl+V！");
})();