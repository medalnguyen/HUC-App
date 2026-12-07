import wx

class MyFrame(wx.Frame):
    def __init__(self):
        super().__init__(None, title="Chọn file", size=(500, 150))
        panel = wx.Panel(self)

        self.picker = wx.FilePickerCtrl(
            panel,
            message="Chọn file checksheet",
            wildcard="Excel (*.xlsx)|*.xlsx|PDF (*.pdf)|*.pdf|Tất cả (*.*)|*.*",
            style=wx.FLP_OPEN | wx.FLP_FILE_MUST_EXIST | wx.FLP_USE_TEXTCTRL
        )
        self.picker.Bind(wx.EVT_FILEPICKER_CHANGED, self.on_file_changed)

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.picker, 0, wx.EXPAND | wx.ALL, 10)
        panel.SetSizer(sizer)

    def on_file_changed(self, event):
        path = self.picker.GetPath()   # đường dẫn đầy đủ
        print("Đã chọn:", path)

app = wx.App()
MyFrame().Show()
app.MainLoop()