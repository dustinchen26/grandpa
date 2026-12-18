from bs4 import BeautifulSoup
import re

# 設定輸入與輸出檔案名稱
INPUT_FILE = "index.html"
OUTPUT_FILE = "index_fixed.html"

with open(INPUT_FILE, "r", encoding="utf-8") as f:
    html_content = f.read()

soup = BeautifulSoup(html_content, "html.parser")

# ==========================================
# 1. 修正「地獄」(ch-6) 章節的照片排版：移至文字底下並左右並排
# ==========================================
ch6_header = soup.find(id="ch-6")
if ch6_header:
    # 蒐集 ch-6 到下一個章節 (ch-7 或 hr.page-break) 之間的所有元素
    elements = []
    curr = ch6_header.find_next_sibling()
    while curr:
        # 遇到下一個章節標題或分隔線就停止
        if curr.name == "hr" and "page-break" in curr.get("class", []):
            break
        if curr.find(id=re.compile(r"^ch-")) or (curr.get("id") and curr.get("id").startswith("ch-")):
            break
        elements.append(curr)
        curr = curr.find_next_sibling()

    text_nodes = []
    photo_cards = []

    for el in elements:
        # 把 float-right-box、photo-row 或獨立的圖片都抽出來
        imgs = el.find_all("img") if el.name != "img" else [el]
        if imgs:
            # 如果是 photo-row 裡面已經有 photo-card，直接保留裡面的 card
            existing_cards = el.find_all(class_="photo-card")
            if existing_cards:
                for card in existing_cards:
                    photo_cards.append(card.extract())
            else:
                # 否則把這個包含圖片的容器轉成 photo-card
                if el.name == "img":
                    card = soup.new_tag("div", attrs={"class": "photo-card"})
                    card.append(el.extract())
                    photo_cards.append(card)
                else:
                    # 移除原本的 float 樣式，改用 photo-card
                    el["class"] = ["photo-card"]
                    el.attrs.pop("style", None)
                    photo_cards.append(el.extract())
        else:
            text_nodes.append(el)

    # 如果有找到照片，將所有照片統一用 .photo-row 包起來，放在「地獄」文字的最後面
    if photo_cards:
        new_row = soup.new_tag("div", attrs={"class": "photo-row hell-photo-grid"})
        for card in photo_cards:
            new_row.append(card)
        
        # 插入在最後一個文字節點之後（如果沒有文字節點，就插在 ch6_header 之後）
        insert_after = text_nodes[-1] if text_nodes else ch6_header
        insert_after.insert_after(new_row)
        print(f"成功重排「地獄」章節，共將 {len(photo_cards)} 張照片移至文字底下並左右並排。")
else:
    print("找不到 id='ch-6' 的章節。")

# ==========================================
# 2. 強化 CSS：確保電腦版並排左右兩張、手機版單欄
# ==========================================
custom_css = """
  /* 強化：地獄章節及雙圖並排樣式 */
  .hell-photo-grid {
    display: grid !important;
    grid-template-columns: repeat(2, 1fr) !important;
    gap: 20px !important;
    align-items: start !important;
    margin: 24px 0 !important;
    clear: both !important;
  }
  .hell-photo-grid .photo-card {
    float: none !important;
    width: 100% !important;
    max-width: 100% !important;
    margin: 0 !important;
  }
  .hell-photo-grid .photo-card img {
    width: 100% !important;
    height: auto !important;
    object-fit: contain !important;
  }
  @media (max-width: 768px) {
    .hell-photo-grid {
      grid-template-columns: 1fr !important;
    }
  }
"""

if soup.head:
    style_tag = soup.new_tag("style")
    style_tag.string = custom_css
    soup.head.append(style_tag)

# ==========================================
# 3. 注入 JavaScript：修復左側目錄點擊與捲動亮起效果、進度條、手機版選單
# ==========================================
custom_js = """
document.addEventListener("DOMContentLoaded", function () {
  const tocLinks = document.querySelectorAll(".toc-link");
  const menuBtn = document.getElementById("menuBtn");
  const tocSidebar = document.getElementById("tocSidebar");
  const tocClose = document.getElementById("tocClose");
  const tocOverlay = document.getElementById("tocOverlay");
  const progressBar = document.getElementById("progressBar");

  // 建立章節目標清單
  const sections = [];
  tocLinks.forEach((link) => {
    const href = link.getAttribute("href");
    if (href && href.startsWith("#")) {
      const target = document.getElementById(href.slice(1));
      if (target) {
        sections.push({ id: href.slice(1), el: target, link: link });
      }
    }
  });

  // 切換左側目錄亮起狀態的函式
  function setActiveLink(id) {
    tocLinks.forEach((link) => {
      if (link.getAttribute("href") === "#" + id) {
        link.classList.add("active");
      } else {
        link.classList.remove("active");
      }
    });
  }

  // 防止點擊跳轉時被 scroll 事件誤判的小旗標
  let isClickScrolling = false;
  let scrollTimeout = null;

  // 綁定點擊事件
  tocLinks.forEach((link) => {
    link.addEventListener("click", function () {
      const href = this.getAttribute("href");
      if (href && href.startsWith("#")) {
        const targetId = href.slice(1);
        setActiveLink(targetId);

        isClickScrolling = true;
        clearTimeout(scrollTimeout);
        scrollTimeout = setTimeout(() => {
          isClickScrolling = false;
        }, 800);
      }
      // 手機版點選後自動收合目錄
      if (tocSidebar && tocOverlay) {
        tocSidebar.classList.remove("open");
        tocOverlay.classList.remove("open");
      }
    });
  });

  // 捲動監聽：自動更新目錄亮起狀態與頂部閱讀進度條
  window.addEventListener("scroll", function () {
    // 1. 更新閱讀進度條
    if (progressBar) {
      const scrollTop = window.scrollY || document.documentElement.scrollTop;
      const docHeight = document.documentElement.scrollHeight - document.documentElement.clientHeight;
      const progress = docHeight > 0 ? (scrollTop / docHeight) * 100 : 0;
      progressBar.style.width = Math.min(100, Math.max(0, progress)) + "%";
    }

    // 2. 更新左側目錄亮起（捲動監聽）
    if (!isClickScrolling && sections.length > 0) {
      let currentId = sections[0].id;
      const offset = 150; // 距離頂部 150px 內即切換為該章節

      for (let i = 0; i < sections.length; i++) {
        const rect = sections[i].el.getBoundingClientRect();
        if (rect.top <= offset) {
          currentId = sections[i].id;
        } else {
          break;
        }
      }

      // 若已捲動到頁面最底部，強制亮起最後一個章節（心得）
      if ((window.innerHeight + window.scrollY) >= document.body.offsetHeight - 50) {
        currentId = sections[sections.length - 1].id;
      }

      setActiveLink(currentId);
    }
  }, { passive: true });

  // 手機版目錄開關
  if (menuBtn && tocSidebar && tocOverlay) {
    menuBtn.addEventListener("click", () => {
      tocSidebar.classList.add("open");
      tocOverlay.classList.add("open");
    });
  }
  if (tocClose && tocSidebar && tocOverlay) {
    tocClose.addEventListener("click", () => {
      tocSidebar.classList.remove("open");
      tocOverlay.classList.remove("open");
    });
  }
  if (tocOverlay && tocSidebar) {
    tocOverlay.addEventListener("click", () => {
      tocSidebar.classList.remove("open");
      tocOverlay.classList.remove("open");
    });
  }
});
"""

if soup.body:
    # 移除舊的重複 script（如果有）
    old_script = soup.find("script", id="fixed-toc-script")
    if old_script:
        old_script.decompose()
    script_tag = soup.new_tag("script", id="fixed-toc-script")
    script_tag.string = custom_js
    soup.body.append(script_tag)

# 寫入新的 HTML 檔案
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write(str(soup))

print(f"處理完成！已產生新的檔案：{OUTPUT_FILE}")
