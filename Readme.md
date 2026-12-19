# 谜题求解器

针对 [puzzle-***.com](https://cn.puzzle-nonograms.com/) 系列逻辑解谜网站的专用轻量级求解与提取工具集，目前不定期开发中。

## 🛠️ 使用方法

常规尺寸谜题：
1. 打开对应网站的页面，按 `F12` 打开控制台（Console）；
2. 复制对应的 `*提取器.js` 代码粘贴并回车，数据会自动复制到剪贴板；
3. 将数据粘贴进 `*求解器.py` ，替换掉两个#之间的内容并运行，即可获得完整解答！

每日/周/月挑战：（早期求解器暂未配置自动抓取器）
1. 在`*求解器.py`中将抓取代码的网址替换成对应网址并运行，即可自动抓取谜题并给出完整解答！

拉丁方阵谜题（异形数独、杀手数独、连续、不等式）还需下载 `latin_mode.py` 才可运行

## 🎯 已收录谜题

1. 马赛克 2026/10/2
2. 扫雷 2026/10/3
3. 方阵和 2026/10/3
4. 高楼 2026/10/3
5. 数和 2026/10/5
6. 黑白 2026/10/13
7. 黑白+ 2026/10/13
8. 星之战 2026/10/14
9. 温度计（含弯曲） 2026/10/18
10. 数邻 2026/10/20
11. 单词寻找 2026/10/21
12. 帐篷 2026/10/24
13. 数回 2026/10/30（困难到写了三天😭）
14. 阴阳 2026/11/3
15. 珍珠 2026/11/10
16. 信号旗 2026/11/12
17. 划斜线 2026/11/14
18. 数方 2026/12/7
19. 异形数独（含三明治） 2026/12/8
20. 杀手数独 2026/12/8
21. 不等式 2026/12/8
22. 连续 2026/12/8
23. 象棋解谜 2026/12/18

## ❌ 不会收录的谜题
1. 数独：市面上已经有足够多更强大的求解器，如SE、[sudoku.coach](sudoku.coach/zh-cn)
2. 拼单词：缺少词库，能拼的单词毫无规律

## 🗺️ 后续计划
1. [ ] 实现更多谜题的求解器；
2. [x] 实现自动抓取网页谜题，优化控制台——输入抓取代码——粘贴到求解器的步骤；
3. [ ] 统一各个求解器的规范，如输出信息、可视化页面等。（全部求解器制作完毕后我将进行一次重制，这些都会在重制版中完成）

## 🔵 其他
1. 本仓库纯属自娱自乐，你（若真的有人来看）可能会发现各种离谱内容；虽然该求解器相对很慢，但你不应该用它来进行人类账号竞速；
2. 求解器目前只写到恰能求解网站的每日/每周/每月挑战的水平，可能无法完全求解更高难度的谜题；对于一些每日/每周/每月挑战难度高的谜题，求解器也可能无法完全求解；
3. 前端 DOM 数据提取器（.js）、可视化页面和极少量求解代码由 AI 辅助生成。

# Puzzle Solver

A lightweight toolkit for solving and extracting logic puzzles specifically designed for the [puzzle-***.com](https://www.puzzle-nonograms.com/) series of logic puzzle websites. Currently under development on an irregular basis.

## 🛠️ How to Use

Regular-Size Puzzles:
1. Open the page of the corresponding website and press `F12` to open the console;
2. Copy the corresponding `*提取器.js` code, paste it, and press Enter. The data will be automatically copied to the clipboard;
3. Paste the data into `*求解器.py`, replace the content between the two # symbols, and run the program to get the complete solution!

Daily/Weekly/Monthly Challenges: (Early solvers do not yet have an automatic crawler configured)

1. In `*求解器.py`, replace the URL of the crawling code with the corresponding URL and run the program. The program will automatically crawl the puzzle and provide a complete solution!

To run Latin square puzzles (including variants sudoku, killer sudoku, futoshiki, and renzoku), you must also download the `latin_mode.py` file.

## 🎯 Included Puzzles

1. mosaic
2. minesweeper
3. kakurasu
4. skyscrapers
5. kakuro
6. binairo
7. binairo+
8. starbattle
9. thermometers(includes curved)
10. dominosa
11. wordsearch
12. tents
13. slitherlink
14. yinyang
15. masyu
16. shingoki
17. slant
18. shikaku
19. variant sudoku (including sandwich)
20. killer sudoku
21. futoshiki
22. renzoku
23. chess puzzles

## ❌ Puzzles That Will Not Be Included
1. Sudoku: There are already plenty of more powerful solvers available, such as SE and [sudoku.coach](sudoku.coach).
2. Boggle: These lack a proper word list, and the words that can be formed follow no discernible pattern.

## 🗺️ Pie in the Sky
1. [ ] Implement more puzzle solvers;
2. [x] Implement automatic scraping of web page puzzles, optimizing the console input—entering scraping code—pasting to the solver steps;
3. [ ] Standardize the specifications of various solvers, such as output information and visualization pages.(Once all the solvers are finished, I will create a remake; all of these will be included in that version.)

## 🔵 Notes
1. This repository is purely for my own amusement; you (if anyone actually visits) might find all sorts of outrageous content;Although this solver is relatively slow, you should not use it for human account speedruns;
2. The solver is currently developed only to the extent required to solve the daily/weekly/monthly challenges found on the website; it may not be capable of fully solving more difficult puzzles, including some of the more challenging daily/weekly/monthly puzzles.
3. The front-end DOM data extractor (.js), the visualization page, and a minimal amount of solver code were generated with the assistance of AI.
