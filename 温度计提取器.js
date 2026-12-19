(function() {
    let paperEl = document.querySelector('.pz-l-paper');
    if (!paperEl) {
        console.error("未找到新版温度计 SVG 图层！");
        return;
    }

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

    // 1. 提取外围 row_tasks 与 col_tasks (自动过滤 *-cnt 计数辅字)
    function extractDock(selector, attr) {
        let els = Array.from(document.querySelectorAll(selector)).filter(el =>
            !Array.from(el.classList).some(cls => cls.endsWith('-cnt'))
        );
        els.sort((a, b) => parseFloat(a.getAttribute(attr)) - parseFloat(b.getAttribute(attr)));
        return els.map(el => ({
            pos: parseFloat(el.getAttribute(attr)),
            val: parseInt(el.textContent.trim(), 10)
        })).filter(it => !isNaN(it.val));
    }

    let colItems = extractDock('.pz-l-dock-top text', 'x');
    let rowItems = extractDock('.pz-l-dock-side text', 'y');
    let col_tasks = colItems.map(it => it.val);
    let row_tasks = rowItems.map(it => it.val);

    // 2. 从 dock 坐标与 paper 计算精确步长与棋盘原点
    let step = colItems.length >= 2 ? (colItems[1].pos - colItems[0].pos) : (rowItems[1].pos - rowItems[0].pos);
    let bbox = paperEl.getBBox();
    let width = col_tasks.length || Math.round(bbox.width / step);
    let height = row_tasks.length || Math.round(bbox.height / step);
    let originX = bbox.x + (bbox.width - width * step) / 2;
    let originY = bbox.y + (bbox.height - height * step) / 2;

    // 3. 解析球头大圆位置 (作为方向兜底校验)
    let bulbCoords = new Set();
    let radii = [];
    let circleList = [];
    getPathStrings('.pz-l-glyph-given .pz-s-th-glass-d').forEach(d => {
        let reg = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*a\s*([\d.-]+)/g;
        let m;
        while ((m = reg.exec(d)) !== null) {
            let r = parseFloat(m[3]);
            radii.push(r);
            circleList.push({ cx: parseFloat(m[1]) + r, cy: parseFloat(m[2]), r });
        }
    });
    if (radii.length) {
        let maxR = Math.max(...radii);
        circleList.filter(c => Math.abs(c.r - maxR) < 2).forEach(({cx, cy}) => {
            let c = Math.floor((cx - originX) / step);
            let r = Math.floor((cy - originY) / step);
            bulbCoords.add(`${r},${c}`);
        });
    }

    // 4. 解析 pz-s-th-glass 有序折线，还原每根温度计
    let thermometers = [];
    getPathStrings('.pz-l-glyph-given .pz-s-th-glass').forEach(d => {
        d.split(/(?=[Mm])/).forEach(sp => {
            if (!sp.trim()) return;
            let regPt = /[MmLl]\s*([\d.-]+)[,\s]+([\d.-]+)/g;
            let coords = [];
            let m;
            while ((m = regPt.exec(sp)) !== null) {
                let x = parseFloat(m[1]), y = parseFloat(m[2]);
                let c = Math.max(0, Math.min(width - 1, Math.floor((x - originX) / step)));
                let r = Math.max(0, Math.min(height - 1, Math.floor((y - originY) / step)));
                if (!coords.length || coords[coords.length - 1][0] !== r || coords[coords.length - 1][1] !== c) {
                    coords.push([r, c]);
                }
            }
            if (coords.length > 0) {
                // 若球头不在首端而在尾端，自动翻转
                let firstKey = `${coords[0][0]},${coords[0][1]}`;
                let lastKey = `${coords[coords.length - 1][0]},${coords[coords.length - 1][1]}`;
                if (!bulbCoords.has(firstKey) && bulbCoords.has(lastKey)) {
                    coords.reverse();
                }
                thermometers.push(coords);
            }
        });
    });

    let pyThermo = thermometers.map(t => `(${t.map(p => `(${p[0]},${p[1]})`).join(',')}${t.length === 1 ? ',' : ''})`).join(',');
    let pyCode = `size = ${width}\n` +
                 `row_tasks = ${JSON.stringify(row_tasks)}\n` +
                 `col_tasks = ${JSON.stringify(col_tasks)}\n` +
                 `thermometers = (${pyThermo}${thermometers.length === 1 ? ',' : ''})`;

    copy(pyCode);
    console.log(`%c✔ 新版温度计提取成功！尺寸: ${width}x${height} | 共 ${thermometers.length} 根温度计`, "color: green; font-weight: bold;");
})();