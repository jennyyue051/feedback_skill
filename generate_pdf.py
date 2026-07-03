#!/usr/bin/env python3
"""将课后反馈 Markdown 报告转换为美化版 PDF。

用法:
    python3 generate_pdf.py <input.md> [output.pdf]

依赖:
    pip3 install fpdf2

字体要求（macOS 默认已含其一）:
    - STHeiti Light.ttc
    - Hiragino Sans GB.ttc
    - PingFang.ttc
"""

import os, re, sys
from fpdf import FPDF

# ── 配色方案 ──
PRIMARY    = (34, 54, 102)   # 深蓝
ACCENT     = (52, 116, 179)  # 中蓝
DARK       = (40, 40, 40)
GRAY       = (130, 130, 130)
LIGHT_BG   = (242, 247, 252)
LIGHT_LINE = (210, 210, 210)
TABLE_HDR  = (34, 54, 102)
TABLE_ROW1 = (248, 250, 253)
TABLE_ROW2 = (238, 244, 250)

MARGIN = 20
W = 170  # 可用文本宽度


def find_cjk_font():
    for p in ['/System/Library/Fonts/STHeiti Light.ttc',
              '/System/Library/Fonts/Hiragino Sans GB.ttc',
              '/System/Library/Fonts/PingFang.ttc',
              '/System/Library/Fonts/STHeiti Medium.ttc']:
        if os.path.exists(p):
            return p
    raise FileNotFoundError("未找到 CJK 字体，请安装 STHeiti 或 PingFang")


class ReportPDF(FPDF):
    def __init__(self, font_path):
        super().__init__()
        self.set_auto_page_break(True, 20)
        self.add_font('CJK', '', font_path)
        self.add_font('CJK', 'B', font_path)

    def c(self, w, h, txt, bold=False, size=11, color=DARK, align='L'):
        """绘制单行文字"""
        self.set_font('CJK', 'B' if bold else '', size)
        self.set_text_color(*color)
        self.cell(w, h, txt, align=align)

    def m(self, w, h, txt, bold=False, size=11, color=DARK):
        """绘制多行文字"""
        self.set_font('CJK', 'B' if bold else '', size)
        self.set_text_color(*color)
        self.multi_cell(w, h, txt, align='L')

    def banner(self, title, subtitle='编程数据结构与算法 · 课后反馈报告'):
        self.set_fill_color(*PRIMARY)
        self.rect(0, 0, 210, 45, 'F')
        self.set_fill_color(*ACCENT)
        self.rect(0, 45, 210, 3, 'F')
        self.set_y(12)
        self.c(0, 10, title, bold=True, size=22, color=(255,255,255), align='C')
        self.ln(14)
        self.c(0, 6, subtitle, size=11, color=(190,208,230), align='C')
        self.set_y(54)

    def info_card(self, name, grade, date):
        y0 = self.get_y()
        self.set_fill_color(*LIGHT_BG)
        self.rect(20, y0, 170, 20, 'F')
        self.set_fill_color(*ACCENT)
        self.rect(20, y0, 3, 20, 'F')
        y = y0 + 3
        for label, val, x_off in [('学生姓名：', name, 28),
                                   ('年　　段：', grade, 85),
                                   ('日　　期：', date, 142)]:
            self.set_xy(x_off, y)
            self.c(18, 6, label, size=9, color=GRAY)
            self.c(36, 6, val, bold=True, size=11)
        self.set_y(y0 + 26)

    def section(self, text):
        self.ln(4)
        y = self.get_y()
        self.set_fill_color(*ACCENT)
        self.rect(MARGIN, y, 3, 11, 'F')
        self.set_xy(28, y + 1)
        self.c(0, 9, text, bold=True, size=14, color=PRIMARY)
        self.ln(13)
        self.set_draw_color(*LIGHT_LINE)
        self.set_line_width(0.2)
        self.line(28, self.get_y(), 190, self.get_y())
        self.ln(5)

    def body(self, txt, size=10.5):
        self.set_x(24)
        self.m(W - 4, 6.5, txt, size=size)

    def bullet(self, txt, bold_prefix=''):
        self.set_x(24)
        y0 = self.get_y()
        self.c(6, 6, '◆', bold=True, size=8, color=ACCENT)
        x1 = self.get_x()
        if bold_prefix:
            bw = self.get_string_width(bold_prefix)
            self.c(bw + 1, 6, bold_prefix, bold=True, size=10)
            self.set_xy(x1 + bw + 1, y0)
            self.m(W - (x1 + bw + 1 - 24) - 4, 6, txt, size=10)
        else:
            self.set_xy(x1, y0)
            self.m(W - (x1 - 24) - 4, 6, txt, size=10)

    def quote(self, txt):
        self.ln(2)
        y0 = self.get_y()
        lines = max(1, len(txt) // 50 + 1)
        h = lines * 7 + 8
        self.set_fill_color(*LIGHT_BG)
        self.rect(24, y0, W - 4, h, 'F')
        self.set_fill_color(*ACCENT)
        self.rect(24, y0, 3, h, 'F')
        self.set_xy(32, y0 + 3)
        self.m(W - 16, 6.5, txt, size=10, color=GRAY)
        self.set_y(y0 + h + 4)

    def sub_header(self, txt):
        self.ln(2)
        self.set_x(24)
        self.c(0, 7, txt, bold=True, size=12, color=PRIMARY)
        self.ln(9)

    def numbered(self, n, txt):
        self.set_x(24)
        self.set_fill_color(*PRIMARY)
        self.c(9, 6, str(n), bold=True, size=8, color=(255,255,255))
        self.set_x(37)
        self.m(W - 17, 6.5, txt, size=10)

    def table(self, headers, rows):
        self.ln(2)
        cw = [22, 70, 74]
        x0 = 24
        self.set_fill_color(*TABLE_HDR)
        self.set_x(x0)
        for h, w in zip(headers, cw):
            self.c(w, 9, h, bold=True, size=9.5, color=(255,255,255))
        self.ln()
        for i, row in enumerate(rows):
            fill = TABLE_ROW1 if i % 2 == 0 else TABLE_ROW2
            self.set_fill_color(*fill)
            self.set_x(x0)
            for j, (cell, w) in enumerate(zip(row, cw)):
                align = 'C' if j == 0 else 'L'
                txt = '  ' + cell if j > 0 else cell
                self.c(w, 8, txt, size=9.5, align=align)
            self.ln()
        self.ln(2)

    def footer(self):
        self.set_y(-18)
        self.set_draw_color(*LIGHT_LINE)
        self.line(MARGIN, self.get_y(), MARGIN + W, self.get_y())
        self.ln(4)
        self.c(0, 5, '本报告由 AI 辅助生成 · 仅供学习参考', size=7.5, color=(180,180,180), align='C')


def parse_md_and_render(md_path: str, pdf_path: str, name: str, grade: str):
    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()

    font_path = find_cjk_font()
    pdf = ReportPDF(font_path)
    pdf.add_page()

    # 从文件提取标题
    lines = content.split('\n')
    title = '课程报告'
    date_str = '——'
    for line in lines:
        if line.startswith('# ') and '课后反馈' in line:
            title = line[2:].replace(' 课后反馈报告', '').strip()
            break
    for line in lines:
        if line.startswith('**日期**'):
            date_str = line.split('：')[-1].strip()
            break

    pdf.banner(title)
    pdf.info_card(name, grade, date_str)

    section_num = 0
    table_rows = []

    for line in lines:
        line = line.rstrip()
        if not line:
            continue
        if line.startswith('# ') or line.startswith('**日期') or \
           line.startswith('**学生姓名') or line.startswith('**学生年龄段') or \
           line.startswith('---'):
            continue

        if line.startswith('## 一'):
            section_num = 1
            pdf.section('一、课堂知识点')
        elif line.startswith('## 二'):
            section_num = 2
            pdf.section('二、课堂情况及学生表现')
        elif line.startswith('## 三'):
            section_num = 3
            pdf.section('三、课后作业')
        elif line.startswith('>'):
            txt = re.sub(r'[\U0001f000-\U0001ffff]', '', line[2:].strip())
            pdf.quote(txt)
        elif line.startswith('|'):
            if '题号' in line or '---' in line:
                continue
            parts = [p.strip() for p in line.split('|') if p.strip()]
            if parts:
                table_rows.append(parts)
        elif line.startswith('- **'):
            txt = line[2:]
            m = re.match(r'\*\*(.+?)\*\*[：:]?\s*(.*)', txt)
            if m:
                pdf.bullet(m.group(2), bold_prefix=m.group(1) + '：')
        elif line.startswith(('**作业说明**', '**建议**')):
            pdf.sub_header(line.strip('*'))
        elif re.match(r'\d\.\s*\*\*', line):
            m = re.match(r'(\d)\.\s*\*\*(.+?)\*\*[：:]?\s*(.*)', line)
            if m:
                pdf.numbered(m.group(1), m.group(2) + '：' + m.group(3))
        elif section_num == 2 and not line.startswith(('-', '>', '#')):
            pdf.body(line)
        elif section_num == 1 and not line.startswith(('-', '>')) and '围绕' in line:
            pdf.body(line)

    if table_rows:
        pdf.table(['题号', '题目', '类型'], table_rows)

    pdf.footer()
    pdf.output(pdf_path)
    return pdf_path


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    md_input = sys.argv[1]
    pdf_output = sys.argv[2] if len(sys.argv) > 2 else md_input.replace('.md', '.pdf')

    # 尝试从文件名推断姓名和年级（可手动修改）
    student_name = os.environ.get('STUDENT_NAME', '学生姓名')
    student_grade = os.environ.get('STUDENT_GRADE', '高中')

    result = parse_md_and_render(md_input, pdf_output, student_name, student_grade)
    print(f'✅ PDF 已生成: {result}')
