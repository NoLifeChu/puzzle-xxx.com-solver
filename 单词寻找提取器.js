(function() {
    let letterEls = Array.from(document.querySelectorAll('.pz-l-text-given text.pz-t-wd-letter'));
    let wordEls = Array.from(document.querySelectorAll('.pz-overlay .word-list > div'));

    if (!letterEls.length || !wordEls.length) {
        console.error("未找到单词寻找字母或单词列表元素！");
        return;
    }

    // 1. 聚类所有唯一行 Y 和列 X 坐标
    function cluster(values) {
        values.sort((a, b) => a - b);
        let res = [];
        values.forEach(v => {
            if (!res.some(existing => Math.abs(existing - v) < 5)) res.push(v);
        });
        return res.sort((a, b) => a - b);
    }

    let items = letterEls.map(t => ({
        x: parseFloat(t.getAttribute('x')),
        y: parseFloat(t.getAttribute('y')),
        ch: t.textContent.trim().toUpperCase()
    }));

    let uniqueY = cluster(items.map(it => it.y));
    let uniqueX = cluster(items.map(it => it.x));
    let height = uniqueY.length;
    let width = uniqueX.length;

    function getNearest(val, arr) {
        let bestIdx = 0, minDiff = 999999;
        for (let i = 0; i < arr.length; i++) {
            let diff = Math.abs(val - arr[i]);
            if (diff < minDiff) { minDiff = diff; bestIdx = i; }
        }
        return bestIdx;
    }

    // 2. 构建字母网格
    let grid = Array.from({length: height}, () => Array(width).fill(''));
    items.forEach(({x, y, ch}) => {
        grid[getNearest(y, uniqueY)][getNearest(x, uniqueX)] = ch;
    });

    // 3. 构建目标单词字典 { "WORD": [] }
    let target = {};
    wordEls.forEach(el => {
        let w = el.textContent.trim().toUpperCase();
        if (w) target[w] = [];
    });

    let pyCode = `size = ${width}\n` +
                 `grid = ${JSON.stringify(grid)}\n` +
                 `target = ${JSON.stringify(target)}`;

    copy(pyCode);
    console.log(`%c✔ 新版单词寻找提取成功！尺寸: ${width}x${height} | 共 ${Object.keys(target).length} 个单词`, "color: green; font-weight: bold;");
})();