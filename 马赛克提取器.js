(function() {
    let paperEl = document.querySelector('.pz-l-paper');
    let textEls = Array.from(document.querySelectorAll('.pz-l-text-given text'));

    if (!paperEl || !textEls.length) {
        console.error("未找到马赛克 SVG 图层！");
        return;
    }

    // 1. 提取所有数字坐标并利用最小差值/公约数测出精确步长 step
    let items = textEls.map(t => ({
        x: parseFloat(t.getAttribute('x')),
        y: parseFloat(t.getAttribute('y')),
        num: parseInt(t.textContent.trim(), 10)
    })).filter(it => !isNaN(it.x) && !isNaN(it.y) && !isNaN(it.num));

    function calcStep(coords) {
        let sorted = Array.from(new Set(coords.map(v => Math.round(v * 10) / 10))).sort((a, b) => a - b);
        let diffs = [];
        for (let i = 1; i < sorted.length; i++) {
            if (sorted[i] - sorted[i - 1] > 5) diffs.push(sorted[i] - sorted[i - 1]);
        }
        if (!diffs.length) return 0;
        let minD = Math.min(...diffs);
        for (let k = 1; k <= 10; k++) {
            let cand = minD / k;
            if (cand < 8) break;
            if (diffs.every(d => Math.abs(d - Math.round(d / cand) * cand) < 2)) {
                return cand;
            }
        }
        return minD;
    }

    let step = calcStep(items.map(it => it.x)) || calcStep(items.map(it => it.y));

    // 2. 用 paper 外框反推真实宽高与棋盘原点
    let bbox = paperEl.getBBox();
    let width = Math.round(bbox.width / step);
    let height = Math.round(bbox.height / step);
    let originX = bbox.x + (bbox.width - width * step) / 2;
    let originY = bbox.y + (bbox.height - height * step) / 2;

    // 3. 填入 task 矩阵 (空为 None，有数字为 int)
    let task = Array.from({length: height}, () => Array(width).fill(null));
    items.forEach(({x, y, num}) => {
        let c = Math.floor((x - originX) / step);
        let r = Math.floor((y - originY) / step);
        if (r >= 0 && r < height && c >= 0 && c < width) {
            task[r][c] = num;
        }
    });

    let pyCode = `task = ${JSON.stringify(task).replace(/null/g, "None")}`;
    copy(pyCode);
    console.log(`%c✔ 新版马赛克提取成功！尺寸: ${width}x${height} | 提取了 ${items.length} 个数字`, "color: green; font-weight: bold;");
})();