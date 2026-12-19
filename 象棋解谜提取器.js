(function() {
    let paper = document.querySelector('.pz-l-paper');
    let glyph = document.querySelector('.pz-l-glyph-given');
    if (!paper || !glyph) {
        console.error("未找到新版象棋 SVG 图层！");
        return;
    }

    // 1. 从 .puzzleInfo 自动识别游戏模式 (中英文双兼容)
    let infoText = (document.querySelector('.puzzleInfo')?.innerText || '').toLowerCase();
    let mode = 'unknown';
    if (infoText.includes('独棋') || infoText.includes('chess ranger')) {
        mode = 'ranger';
    } else if (infoText.includes('单人象棋') || infoText.includes('solo chess')) {
        mode = 'solo';
    } else if (infoText.includes('背水一战') || infoText.includes('chess melee')) {
        mode = 'melee';
    }

    const SIG_MAP = {
        'Mccccchcccccz': 'P',
        'Mcccccccczmccccccccccccz': 'B',
        'Mlcccccccccclcccz': 'N',
        'Mlllllllllllllllllllllllllz': 'R',
        'Mlcccccllllcccccllccccclccccccccccclccccczmccccz': 'Q',
        'Mccccclclcccz': 'K',
        'Mccccclllcccccccccz': 'P',
        'Mccllccccccclcclcccccccccccccllcccllccccccllcz': 'B',
        'Mclllcccccccccllclccccllccllcccclcllcccclccz': 'N',
        'Mlllllllllllllllllllllllllllllllllllllllz': 'R',
        'Mlccccccccllccccccccllccccccccllcccccccclccllcccccccllccccllcccccccccllcccclccccccccz': 'Q',
        'Mccllccllcccccccccllcccclcccccccccllcclz': 'K'
    };

    let b = paper.getBBox();
    let step = b.width / 8;
    let items = [];

    glyph.querySelectorAll('path[class*="pz-s-ch-p"]').forEach(p => {
        let cls = p.getAttribute('class') || '';
        let color = cls.includes('ch-b') ? 'b' : (cls.includes('ch-moved') ? 'g' : 'w');

        let sig = (p.getAttribute('d') || '').replace(/[^a-zA-Z]/g, '');
        let piece = SIG_MAP[sig];
        if (!piece) {
            console.warn("遇到未收录的棋子指纹:", sig, cls);
            return;
        }

        let box = p.getBBox();
        let x = Math.floor((box.x + box.width / 2 - b.x) / step);
        let y = 7 - Math.floor((box.y + box.height / 2 - b.y) / step);

        items.push(`(${x}, ${y}): ('${piece}', '${color}')`);
    });

    let pyCode = `mode = '${mode}'\n` +
                 `board = {\n    ` + items.join(',\n    ') + `\n}`;
    copy(pyCode);
    console.log(`%c✔ 象棋提取成功！模式: ${mode} | 共识别 ${items.length} 颗棋子`, "color: green; font-weight: bold;");
})();