import re
from bs4 import BeautifulSoup

# 設定讀取與輸出的檔案名稱
input_file = 'index.html'
output_file = 'index_fixed.html'

# 1. 讀取原始 HTML
with open(input_file, 'r', encoding='utf-8') as f:
    html_content = f.read()

soup = BeautifulSoup(html_content, 'html.parser')

# ==========================================
# 修正 1：修復左邊目錄與「回到封面頂端」的跳轉連結
# ==========================================
# 將 file:///...#ch-1 修正為純錨點 #ch-1
fixed_links_count = 0
for a in soup.find_all('a', href=True):
    href = a['href']
    if '#' in href and ('file:///' in href or 'index_updated.html' in href):
        anchor = '#' + href.split('#')[-1]
        a['href'] = anchor
        fixed_links_count += 1

print(f'已修正 {fixed_links_count} 個目錄/錨點連結。')

# ==========================================
# 修正 2：移除儲存網頁時殘留的無效本機 CSS link
# ==========================================
for link in soup.find_all('link', href=True):
    if '_files/css2' in link['href']:
        link.decompose()
        print('已移除無效的本機 CSS 連結。')

# ==========================================
# 修正 3：刪除「澄清湖郊遊由外公幫全家照的照片▲」底下的垂直愛心圖片
# ==========================================
removed_hearts = 0

# 先尋找包含「澄清湖」或「外公幫全家照」的文字節點
target_caption = soup.find(string=re.compile(r'澄清湖.*全家|外公幫全家'))

if target_caption:
    # 找到該文字所在的父層標籤 (通常是 <p>、<div> 或 <figcaption>)
    parent_node = target_caption.find_parent(['p', 'div', 'figcaption'])
    if parent_node:
        # 1. 先檢查父層的 class 是否有明顯的愛心區塊並刪除
        # 2. 往後搜尋緊鄰的兄弟節點 (siblings)，刪除愛心圖片或愛心容器
        curr = parent_node.find_next_sibling()
        while curr:
            # 如果已經遇到下一張正式照片、章節標題或分隔線，就停止搜尋
            if curr.name in ['hr', 'section', 'h1', 'h2', 'h3']:
                break
            if (
                curr.get('class')
                and any(
                    c in ' '.join(curr.get('class'))
                    for c in ['chapter-header', 'photo-row']
                )
            ):
                break

            # 判斷是否為愛心裝飾區塊或愛心圖片
            curr_str = str(curr).lower()
            is_heart_div = (
                curr.name == 'div'
                and curr.get('class')
                and any(
                    k in ' '.join(curr.get('class')).lower()
                    for k in ['heart', 'gratitude']
                )
            )
            is_heart_img = curr.name == 'img' and (
                'heart' in (curr.get('alt') or '').lower()
                or '愛心' in (curr.get('alt') or '')
                or 'heart' in (curr.get('src') or '').lower()
            )
            # 若是一個包含多張圖片(且圖片寬度較小或 alt 為愛心)的區塊
            imgs_inside = curr.find_all('img')
            has_heart_inside = any(
                '愛心' in (i.get('alt') or '')
                or 'heart' in (i.get('alt') or '').lower()
                for i in imgs_inside
            )

            next_node = curr.find_next_sibling()
            if is_heart_div or is_heart_img or has_heart_inside:
                curr.decompose()
                removed_hearts += 1
            curr = next_node

# 保險起見：全文也檢查並移除 alt 含有「愛心」或 class 為 gratitude-heart-strip / hearts-divider 的垂直裝飾區塊
for heart_el in soup.find_all(class_=re.compile(r'hearts?-divider|gratitude-heart-strip')):
    heart_el.decompose()
    removed_hearts += 1

print(f'已刪除 {removed_hearts} 個愛心圖片/區塊元素。')

# ==========================================
# 輸出修正後的新 HTML
# ==========================================
with open(output_file, 'w', encoding='utf-8') as f:
    f.write(str(soup))

print(f'處理完成！已產生新檔案：{output_file}')
