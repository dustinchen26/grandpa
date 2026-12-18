from pathlib import Path
import re

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "index.html"
OUTPUT_FILE = BASE_DIR / "index_fixed.html"

CLEAN_FIX_STYLE = """<style id="iphone-readability-fix">
  html {
    font-size: 16px !important;
    -webkit-text-size-adjust: 100% !important;
  }

  body {
    font-family: "Noto Sans TC", "Microsoft JhengHei", "PingFang TC", sans-serif !important;
    overflow-x: clip !important;
  }

  /* 電腦版（> 960px）：右邊內文放大但行距收緊、左邊目錄收緊 */
  @media (min-width: 961px) {
    body {
      font-size: 18px !important;
      line-height: 1.45 !important;
    }

    .book-container p,
    .book-container li,
    .book-container dd,
    .book-container blockquote {
      font-size: 18px !important;
      line-height: 1.45 !important;
      margin-top: 0 !important;
      margin-bottom: 0.65rem !important;
    }

    .web-intro,
    .chapter-supplement {
      font-size: 16.5px !important;
      line-height: 1.42 !important;
    }

    .caption-red,
    .caption-hollow,
    .auto-caption-context,
    figcaption {
      font-size: 15px !important;
      line-height: 1.35 !important;
    }

    /* 左側目錄：縮小上下間距與行高 */
    .toc-sidebar {
      padding: 14px 12px !important;
    }

    .toc-list li {
      margin-bottom: 1px !important;
    }

    .toc-link {
      font-size: 14px !important;
      line-height: 1.25 !important;
      padding: 4px 8px !important;
      gap: 7px !important;
      align-items: flex-start !important;
    }

    .toc-num {
      font-size: 12px !important;
      line-height: 1.2 !important;
      padding: 2px 5px !important;
      min-width: 30px !important;
    }

    .toc-top-btn {
      margin-top: 10px !important;
      padding: 6px 10px !important;
      font-size: 13px !important;
    }
  }

  /* 手機／平板版（<= 960px）：維持較緊湊好讀的字級與行距 */
  @media (max-width: 960px) {
    body {
      font-size: 14px !important;
      line-height: 1.38 !important;
    }

    .book-container p,
    .book-container li,
    .book-container dd,
    .book-container blockquote {
      font-size: 14px !important;
      line-height: 1.38 !important;
      margin-top: 0 !important;
      margin-bottom: 0.55rem !important;
    }

    .web-intro,
    .chapter-supplement {
      font-size: 14px !important;
      line-height: 1.4 !important;
    }

    .caption-red,
    .caption-hollow,
    .auto-caption-context,
    figcaption {
      font-size: 13px !important;
      line-height: 1.32 !important;
    }
  }

  /* 封面楓葉不擋字（兩端共用） */
  .cover-meta {
    position: static !important;
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    gap: 8px !important;
    margin-top: 12px !important;
  }

  .cover-meta .leaf-left,
  .cover-meta .leaf-right {
    position: static !important;
    left: auto !important;
    right: auto !important;
    top: auto !important;
    bottom: auto !important;
    width: 64px !important;
    max-width: 64px !important;
    max-height: 64px !important;
    margin: 0 !important;
    box-shadow: none !important;
    border-radius: 0 !important;
    opacity: 0.85 !important;
    display: inline-block !important;
  }

  .cover-meta .school-name {
    font-size: 1.25rem !important;
    line-height: 1.4 !important;
    margin-bottom: 4px !important;
  }

  .cover-meta .student-info {
    font-size: 15px !important;
    line-height: 1.65 !important;
    text-align: center !important;
  }

  @media (min-width: 480px) {
    .cover-meta-leaves-row {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 14px;
      margin-bottom: 4px;
    }
  }

  @media (max-width: 600px) {
    .book-container {
      padding: 16px 14px 28px !important;
    }

    .cover-meta .leaf-left,
    .cover-meta .leaf-right {
      display: none !important;
    }
  }
</style>"""


def fix_html(html: str) -> str:
    # 1. 移除會干擾行距的舊 line-webview-fix 區塊
    html = re.sub(
        r'<style id="line-webview-fix">.*?</style>\s*',
        "",
        html,
        flags=re.DOTALL,
    )

    # 2. 將 .cover-meta 內的楓葉移出文字區塊，改為分層排列避免疊字
    def reorder_cover_meta(match: re.Match) -> str:
        inner = match.group(1)
        leaves = re.findall(r'<img[^>]*class="[^"]*leaf-(?:left|right)[^"]*"[^>]*/?>', inner)
        cleaned_inner = re.sub(
            r'<img[^>]*class="[^"]*leaf-(?:left|right)[^"]*"[^>]*/?>\s*',
            "",
            inner,
        ).strip()
        leaves_block = (
            f'<div class="cover-meta-leaves-row" aria-hidden="true">{"".join(leaves)}</div>'
            if leaves
            else ""
        )
        return f'<div class="cover-meta">\n{leaves_block}\n{cleaned_inner}\n</div>'

    html = re.sub(
        r'<div class="cover-meta">(.*?)</div>\s*</section>',
        lambda m: reorder_cover_meta(m) + "\n</section>",
        html,
        flags=re.DOTALL,
    )

    # 3. 修正缺少 #backToTop 元素時可能拋錯的監聽器
    html = re.sub(
        r"(?<!if \(backToTop\) )backToTop\.addEventListener\('click',",
        "if (backToTop) backToTop.addEventListener('click',",
        html,
    )

    # 4. 若先前已執行過，先移除舊的 iphone-readability-fix 再注入新版
    html = re.sub(
        r'<style id="iphone-readability-fix">.*?</style>\s*',
        "",
        html,
        flags=re.DOTALL,
    )

    if "</head>" in html:
        html = html.replace("</head>", f"{CLEAN_FIX_STYLE}\n</head>", 1)
    else:
        html = CLEAN_FIX_STYLE + "\n" + html

    return html


def main() -> None:
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"找不到 {INPUT_FILE}")

    raw = INPUT_FILE.read_text(encoding="utf-8")
    fixed = fix_html(raw)
    OUTPUT_FILE.write_text(fixed, encoding="utf-8")
    print(f"已產生：{OUTPUT_FILE}")


if __name__ == "__main__":
    main()