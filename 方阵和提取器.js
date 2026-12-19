(function() {
    let colEls = Array.from(document.querySelectorAll('.pz-l-dock-top text.pz-t-kk-clue'));
    let rowEls = Array.from(document.querySelectorAll('.pz-l-dock-side text.pz-t-kk-clue'));

    if (!colEls.length || !rowEls.length) {
        console.error("未找到方阵和 .pz-t-kk-clue 元素！");
        return;
    }

    colEls.sort((a, b) => parseFloat(a.getAttribute('x')) - parseFloat(b.getAttribute('x')));
    rowEls.sort((a, b) => parseFloat(a.getAttribute('y')) - parseFloat(b.getAttribute('y')));

    let col_task = colEls.map(el => parseInt(el.textContent.trim(), 10));
    let row_task = rowEls.map(el => parseInt(el.textContent.trim(), 10));

    let pyCode = `row_task = ${JSON.stringify(row_task)}\n` +
                 `col_task = ${JSON.stringify(col_task)}`;

    copy(pyCode);
    console.log(`%c✔ 新版方阵和提取成功！尺寸: ${col_task.length}x${row_task.length}`, "color: green; font-weight: bold;");
    console.log("row_task:", row_task);
    console.log("col_task:", col_task);
})();