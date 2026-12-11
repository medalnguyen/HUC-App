# -*- coding: utf-8 -*-
"""Bộ lọc kiểu Excel (AutoFilter) dùng chung cho wx.grid.Grid.

- Icon vẽ bằng code (không cần file .png): nút ▼, phễu khi cột đang lọc, Sort A→Z / Z→A, Clear Filter.
- ExcelFilterDialog: popup Sort, Clear Filter, Search, (Select All) + danh sách giá trị, OK / Cancel.
- paint_filter_header(): tự vẽ tiêu đề cột kèm nút ▼ / phễu ở góc phải.
"""

import wx

BLANK = "(Blanks)"
SELECT_ALL = "(Select All)"
ICON = 16                                                        # Kích thước icon (px)
BTN_MARGIN = 3                                                   # Khoảng cách nút ▼ tới mép phải cột

GREY = wx.Colour(120, 120, 120)
GREEN = wx.Colour(33, 115, 70)                                   # Xanh lá kiểu Excel
RED = wx.Colour(200, 40, 40)


# ============================================================
#  VẼ ICON BẰNG CODE
# ============================================================
def _new_icon(draw):
    """Tạo bitmap 16x16 nền trong suốt rồi gọi draw(gc) để vẽ."""
    bmp = wx.Bitmap.FromRGBA(ICON, ICON, 0, 0, 0, 0)
    dc = wx.MemoryDC(bmp)
    gc = wx.GraphicsContext.Create(dc)
    draw(gc)
    del gc
    dc.SelectObject(wx.NullBitmap)
    return bmp


def _triangle(gc, x, y, w, colour):
    """Tam giác chỉ xuống, đỉnh trên-trái tại (x, y), rộng w."""
    p = gc.CreatePath()
    p.MoveToPoint(x, y)
    p.AddLineToPoint(x + w, y)
    p.AddLineToPoint(x + w / 2, y + w / 2 + 1)
    p.CloseSubpath()
    gc.SetPen(wx.TRANSPARENT_PEN)
    gc.SetBrush(wx.Brush(colour))
    gc.FillPath(p)


def _funnel(gc, x, y, w, h, colour):
    """Biểu tượng phễu lọc."""
    p = gc.CreatePath()
    p.MoveToPoint(x, y)
    p.AddLineToPoint(x + w, y)
    p.AddLineToPoint(x + w * 0.6, y + h * 0.5)
    p.AddLineToPoint(x + w * 0.6, y + h)
    p.AddLineToPoint(x + w * 0.4, y + h * 0.85)
    p.AddLineToPoint(x + w * 0.4, y + h * 0.5)
    p.CloseSubpath()
    gc.SetPen(wx.TRANSPARENT_PEN)
    gc.SetBrush(wx.Brush(colour))
    gc.FillPath(p)


def _button_frame(gc):
    gc.SetPen(wx.Pen(wx.Colour(160, 160, 160)))
    gc.SetBrush(wx.Brush(wx.Colour(250, 250, 250)))
    gc.DrawRoundedRectangle(0.5, 0.5, ICON - 1, ICON - 1, 2)


def _draw_dropdown(gc):
    _button_frame(gc)
    _triangle(gc, 4, 6, 8, GREY)


def _draw_dropdown_filtered(gc):
    _button_frame(gc)
    _funnel(gc, 2, 3, 8, 10, GREEN)
    _triangle(gc, 10, 9, 4, GREY)


def _draw_sort(desc):
    top, bottom = ("Z", "A") if desc else ("A", "Z")

    def draw(gc):
        f = wx.Font(6, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD)
        gc.SetFont(f, RED if desc else GREEN)
        gc.DrawText(top, 1, 0)
        gc.SetFont(f, GREY)
        gc.DrawText(bottom, 1, 8)
        gc.SetPen(wx.Pen(GREY, 1))
        gc.StrokeLine(12, 2, 12, 12)
        _triangle(gc, 9, 11, 6, GREY)
    return draw


def _draw_clear_filter(gc):
    _funnel(gc, 1, 2, 10, 12, GREY)
    gc.SetPen(wx.Pen(RED, 2))
    gc.StrokeLine(9, 9, 15, 15)
    gc.StrokeLine(15, 9, 9, 15)


_ICON_DRAWERS = {
    "dropdown": _draw_dropdown,
    "dropdown_filtered": _draw_dropdown_filtered,
    "sort_asc": _draw_sort(False),
    "sort_desc": _draw_sort(True),
    "clear_filter": _draw_clear_filter,
}
_icon_cache = {}


def get_icon(name):
    """Lấy icon theo tên (tạo 1 lần rồi dùng lại; phải gọi sau khi đã có wx.App)."""
    if name not in _icon_cache:
        _icon_cache[name] = _new_icon(_ICON_DRAWERS[name])
    return _icon_cache[name]


# ============================================================
#  TIỆN ÍCH
# ============================================================
def sort_key(v):
    """Số so sánh theo số (kể cả '100%', '1,234'), chữ theo alphabet, ô trống xếp cuối."""
    s = str(v).strip()
    if s == "" or s == BLANK:
        return (2, 0.0, "")
    try:
        return (0, float(s.rstrip("%").replace(",", "")), "")
    except ValueError:
        return (1, 0.0, s.lower())


# ============================================================
#  POPUP FILTER
# ============================================================
class ExcelFilterDialog(wx.Dialog):
    """Sau ShowModal() == wx.ID_OK: đọc .sort_order ("asc"/"desc"/None) và .checked (set giá trị được giữ)."""

    def __init__(self, parent, values, checked, pos, is_filtered):
        super().__init__(parent, pos=pos, style=wx.BORDER_SIMPLE)
        self.values = values
        self.checked = set(checked)
        self.visible = list(values)
        self.sort_order = None

        p = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)

        b_az = wx.Button(p, label="  Sort A to Z", style=wx.BU_LEFT)
        b_za = wx.Button(p, label="  Sort Z to A", style=wx.BU_LEFT)
        b_clear = wx.Button(p, label="  Clear Filter", style=wx.BU_LEFT)
        b_az.SetBitmap(get_icon("sort_asc"))
        b_za.SetBitmap(get_icon("sort_desc"))
        b_clear.SetBitmap(get_icon("clear_filter"))
        b_clear.Enable(is_filtered)                              # Giống Excel: mờ khi cột chưa lọc

        self.search = wx.SearchCtrl(p)
        self.search.SetDescriptiveText("Search")
        self.search.ShowCancelButton(True)
        self.clb = wx.CheckListBox(p, size=(240, 240))

        ok = wx.Button(p, wx.ID_OK, "OK")
        cancel = wx.Button(p, wx.ID_CANCEL, "Cancel")
        ok.SetBitmap(wx.ArtProvider.GetBitmap(wx.ART_TICK_MARK, wx.ART_BUTTON, (ICON, ICON)))
        cancel.SetBitmap(wx.ArtProvider.GetBitmap(wx.ART_CROSS_MARK, wx.ART_BUTTON, (ICON, ICON)))
        ok.SetDefault()

        for b in (b_az, b_za):
            s.Add(b, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 4)
        s.Add(wx.StaticLine(p), 0, wx.EXPAND | wx.ALL, 4)
        s.Add(b_clear, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 4)
        s.Add(self.search, 0, wx.EXPAND | wx.ALL, 4)
        s.Add(self.clb, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 4)
        bs = wx.BoxSizer(wx.HORIZONTAL)
        bs.Add(ok, 0, wx.RIGHT, 4)
        bs.Add(cancel)
        s.Add(bs, 0, wx.ALIGN_RIGHT | wx.ALL, 4)
        p.SetSizer(s)
        s.Fit(self)
        self._keep_on_screen(pos)

        b_az.Bind(wx.EVT_BUTTON, lambda e: self._sort("asc"))
        b_za.Bind(wx.EVT_BUTTON, lambda e: self._sort("desc"))
        b_clear.Bind(wx.EVT_BUTTON, self._on_clear)
        self.search.Bind(wx.EVT_TEXT, self._on_search)
        self.clb.Bind(wx.EVT_CHECKLISTBOX, self._on_check)
        ok.Bind(wx.EVT_BUTTON, self._on_ok)

        self._refresh_list()
        self.search.SetFocus()

    def _keep_on_screen(self, pos):
        """Dời popup vào trong màn hình nếu cột nằm sát mép phải / dưới."""
        idx = wx.Display.GetFromPoint(wx.Point(pos))
        area = wx.Display(idx if idx != wx.NOT_FOUND else 0).GetClientArea()
        w, h = self.GetSize()
        x = max(area.x, min(pos[0], area.Right - w))
        y = max(area.y, min(pos[1], area.Bottom - h))
        self.SetPosition((x, y))

    def _refresh_list(self):
        self.clb.Freeze()
        self.clb.Set([SELECT_ALL] + [str(v) for v in self.visible])
        for i, v in enumerate(self.visible, start=1):
            if v in self.checked:
                self.clb.Check(i, True)
        self.clb.Thaw()
        self._update_select_all()

    def _update_select_all(self):
        all_on = bool(self.visible) and all(v in self.checked for v in self.visible)
        self.clb.Check(0, all_on)

    def _on_check(self, evt):
        idx = evt.GetInt()
        if idx == 0:
            on = self.clb.IsChecked(0)
            self.clb.Freeze()
            for i, v in enumerate(self.visible, start=1):
                self.clb.Check(i, on)
                (self.checked.add if on else self.checked.discard)(v)
            self.clb.Thaw()
        else:
            v = self.visible[idx - 1]
            if self.clb.IsChecked(idx):
                self.checked.add(v)
            else:
                self.checked.discard(v)
            self._update_select_all()

    def _on_search(self, evt):
        txt = self.search.GetValue().strip().lower()
        self.visible = [v for v in self.values if txt in str(v).lower()]
        self._refresh_list()

    def _sort(self, order):
        self.sort_order = order
        self.EndModal(wx.ID_OK)

    def _on_clear(self, evt):
        self.checked = set(self.values)
        self.EndModal(wx.ID_OK)

    def _on_ok(self, evt):
        if self.search.GetValue().strip():                       # Đang search -> chỉ giữ kết quả search (giống Excel)
            self.checked &= set(self.visible)
        if not self.checked:
            wx.MessageBox("Chọn ít nhất một giá trị.", "Filter", wx.OK | wx.ICON_INFORMATION, self)
            return
        self.EndModal(wx.ID_OK)


# ============================================================
#  VẼ TIÊU ĐỀ CỘT CÓ NÚT ▼ / PHỄU
# ============================================================
def paint_filter_header(grid, has_button, is_filtered):
    """Gọi trong EVT_PAINT của grid.GetGridColLabelWindow().

    has_button(col) -> bool : cột có nút lọc không (vd. cột checkbox thì không).
    is_filtered(col) -> bool: cột đang lọc -> vẽ phễu thay cho ▼.
    """
    win = grid.GetGridColLabelWindow()
    dc = wx.PaintDC(win)
    w, h = win.GetClientSize()
    xoff, _ = grid.CalcUnscrolledPosition(0, 0)                  # Độ cuộn ngang
    renderer = wx.RendererNative.Get()
    dc.SetFont(grid.GetLabelFont())
    dc.SetTextForeground(grid.GetLabelTextColour())

    for c in range(grid.GetNumberCols()):
        cw = grid.GetColSize(c)
        x = grid.GetColLeft(c) - xoff
        if cw <= 0 or x + cw < 0 or x > w:
            continue
        renderer.DrawHeaderButton(win, dc, wx.Rect(x, 0, cw, h))
        label = grid.GetColLabelValue(c)

        if not has_button(c):
            dc.DrawLabel(label, wx.Rect(x, 0, cw, h), wx.ALIGN_CENTER)
            continue

        bmp = get_icon("dropdown_filtered" if is_filtered(c) else "dropdown")
        dc.DrawBitmap(bmp, x + cw - ICON - BTN_MARGIN, (h - ICON) // 2, True)

        text_rect = wx.Rect(x + 4, 0, max(cw - ICON - 10, 0), h)  # Cắt chữ, không đè lên nút
        dc.SetClippingRegion(text_rect)
        dc.DrawLabel(label, text_rect, wx.ALIGN_LEFT | wx.ALIGN_CENTER_VERTICAL)
        dc.DestroyClippingRegion()
