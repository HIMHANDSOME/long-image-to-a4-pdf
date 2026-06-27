r"""
长图片转换为A4 PDF工具 (通用版)
- 将长图片按A4比例裁切为多页PDF
- 相邻页面间保留可配置的内容重叠（默认20%）
- 自动跳过已转换的图片

用法:
    python convert_to_a4_pdf.py [目录] [选项]

参数:
    目录              要处理的目录路径，默认为当前目录
    -o, --output      输出目录，默认与输入目录相同
    -r, --overlap     重叠率 (0.0~1.0)，默认 0.20 (即20%)
    -f, --force       强制重新转换，忽略已存在的PDF
    -h, --help        显示帮助信息

示例:
    python convert_to_a4_pdf.py                          # 处理当前目录
    python convert_to_a4_pdf.py D:/images                # 处理指定目录
    python convert_to_a4_pdf.py . -r 0.25                # 25%重叠
    python convert_to_a4_pdf.py . -o D:/output           # 输出到其他目录
    python convert_to_a4_pdf.py . -r 0.25 --force        # 强制重新转换所有文件
"""

from PIL import Image
import os
import sys
import argparse

# A4 宽高比: 210mm × 297mm = 1 : √2 ≈ 1.4143
A4_RATIO = 297.0 / 210.0

# 支持的图片格式
SUPPORTED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tiff', '.tif'}

# 输出文件名后缀
OUTPUT_SUFFIX = "_A4裁切.pdf"


def get_output_path(image_path, output_dir):
    """根据图片路径生成对应的PDF输出路径"""
    basename = os.path.splitext(os.path.basename(image_path))[0]
    return os.path.join(output_dir, f"{basename}{OUTPUT_SUFFIX}")


def process_image(filepath, output_path, overlap):
    """
    处理单张长图片，裁切为A4页面并保存为PDF。

    返回: (success: bool, message: str)
    """
    filename = os.path.basename(filepath)

    print(f"处理: {filename}")
    img = Image.open(filepath)

    # 确保为 RGB 模式（PDF需要）
    if img.mode not in ('RGB', 'L', '1', 'P'):
        img = img.convert('RGB')
    elif img.mode != 'RGB':
        img = img.convert('RGB')

    W, H = img.size
    print(f"  原始尺寸: {W} × {H} 像素 (宽高比 1:{H/W:.2f})")

    # 每页在原始图上对应的高度（保持宽度不变，高度按A4比例）
    page_h = int(W * A4_RATIO)

    if H <= page_h:
        # 图片不够一页A4高，不需要裁切，直接放一页
        print(f"  图片高度 ≤ A4页面高度，无需裁切")
        tops = [0]
        step = 0
    else:
        # 步长 = 页面高度 × (1 - 重叠率)
        step = int(page_h * (1.0 - overlap))
        if step < 1:
            step = 1  # 防止极端情况

        print(f"  每页覆盖高度: {page_h}px, 步长: {step}px (重叠 {overlap*100:.0f}%)")

        # 计算每页的起始位置
        tops = []
        top = 0
        while top < H - page_h:
            tops.append(top)
            top += step
        # 最后一页对齐到底部，确保底部内容不遗漏
        last_top = H - page_h
        if not tops or tops[-1] < last_top:
            tops.append(last_top)

    n_pages = len(tops)
    print(f"  共 {n_pages} 页")

    pages = []
    for i, top in enumerate(tops):
        bottom = top + page_h

        # 确保不超出原图范围
        if bottom > H:
            bottom = H
            top = max(0, H - page_h)

        crop = img.crop((0, top, W, bottom))

        # 如果裁切后高度不足 page_h（仅最后一页可能发生），补白
        if crop.size[1] < page_h:
            padded = Image.new('RGB', (W, page_h), (255, 255, 255))
            padded.paste(crop, (0, 0))
            crop = padded

        pages.append(crop)

        # 显示重叠信息
        overlap_info = ""
        if i > 0:
            prev_bottom = tops[i-1] + page_h
            actual_overlap = prev_bottom - top
            overlap_pct = actual_overlap / page_h * 100
            overlap_info = f"  重叠: {actual_overlap}px ({overlap_pct:.1f}%)"
        print(f"    第{i+1}/{n_pages}页: top={top}{overlap_info}")

    # 计算DPI使PDF页面为A4大小
    # A4 = 595.28 × 841.89 points, dpi = pixels * 72 / points
    dpi = W * 72.0 / 595.28

    # 保存为多页PDF
    pages[0].save(
        output_path,
        format='PDF',
        save_all=True,
        append_images=pages[1:],
        resolution=dpi
    )

    output_size = os.path.getsize(output_path)
    print(f"  [OK] 已保存: {os.path.basename(output_path)} ({output_size/1024/1024:.1f} MB)")
    return True


def main():
    parser = argparse.ArgumentParser(
        description='长图片 → A4裁切PDF 转换工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python convert_to_a4_pdf.py                        # 处理当前目录
  python convert_to_a4_pdf.py D:/images              # 处理指定目录
  python convert_to_a4_pdf.py . -r 0.25              # 25%重叠
  python convert_to_a4_pdf.py . -o D:/output         # 输出到其他目录
  python convert_to_a4_pdf.py . -f                   # 强制重新转换
        """
    )
    parser.add_argument(
        'directory', nargs='?', default='.',
        help='要处理的目录路径 (默认: 当前目录)'
    )
    parser.add_argument(
        '-o', '--output', default=None,
        help='输出目录 (默认: 与输入目录相同)'
    )
    parser.add_argument(
        '-r', '--overlap', type=float, default=0.20,
        help='相邻页面重叠率 0.0~1.0 (默认: 0.20 = 20%%)'
    )
    parser.add_argument(
        '-f', '--force', action='store_true',
        help='强制重新转换，即使PDF已存在'
    )

    args = parser.parse_args()

    # 验证目录
    input_dir = os.path.abspath(args.directory)
    if not os.path.isdir(input_dir):
        print(f"错误: 目录不存在 - {input_dir}")
        sys.exit(1)

    output_dir = os.path.abspath(args.output) if args.output else input_dir
    os.makedirs(output_dir, exist_ok=True)

    # 验证重叠率
    if not 0.0 <= args.overlap <= 1.0:
        print(f"错误: 重叠率必须在 0.0~1.0 之间，当前值: {args.overlap}")
        sys.exit(1)

    overlap = args.overlap

    # 收集图片文件
    image_files = []
    for f in os.listdir(input_dir):
        ext = os.path.splitext(f)[1].lower()
        if ext in SUPPORTED_EXTENSIONS:
            image_files.append(f)

    if not image_files:
        print(f"未找到图片文件！支持的格式: {', '.join(sorted(SUPPORTED_EXTENSIONS))}")
        print(f"搜索目录: {input_dir}")
        return

    image_files.sort()

    # 分类：待转换 vs 已转换
    to_process = []
    skipped = []

    for f in image_files:
        filepath = os.path.join(input_dir, f)
        output_path = get_output_path(filepath, output_dir)

        if not args.force and os.path.exists(output_path):
            skipped.append((f, output_path))
        else:
            to_process.append((f, filepath, output_path))

    # 输出摘要
    print(f"{'='*60}")
    print(f"输入目录: {input_dir}")
    print(f"输出目录: {output_dir}")
    print(f"重叠率:   {overlap*100:.0f}%")
    print(f"强制模式: {'是' if args.force else '否'}")
    print(f"{'='*60}")
    print(f"图片文件总数: {len(image_files)}")
    print(f"  待转换: {len(to_process)}")
    print(f"  已跳过: {len(skipped)}")
    print()

    if skipped:
        print("已跳过的文件 (PDF已存在，使用 -f 强制重新转换):")
        for f, pdf_path in skipped:
            size_mb = os.path.getsize(pdf_path) / 1024 / 1024
            print(f"  - {f}  ->  {os.path.basename(pdf_path)} ({size_mb:.1f} MB)")
        print()

    if not to_process:
        print("没有需要转换的文件。")
        return

    # 执行转换
    success_count = 0
    fail_count = 0

    for f, filepath, output_path in to_process:
        try:
            process_image(filepath, output_path, overlap)
            success_count += 1
        except Exception as e:
            print(f"  [FAIL] 转换失败: {e}")
            import traceback
            traceback.print_exc()
            fail_count += 1
        print()

    print(f"{'='*60}")
    print(f"转换完成: 成功 {success_count}, 失败 {fail_count}, 跳过 {len(skipped)}")
    print(f"输出目录: {output_dir}")


if __name__ == '__main__':
    main()
