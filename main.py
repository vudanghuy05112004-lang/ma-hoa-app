"""Điểm khởi chạy chương trình mã hóa tổng hợp."""

from giao_dien.cua_so_chinh import App


def main():
    try:  # giúp giao diện sắc nét trên Windows có phóng to màn hình
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    App().mainloop()


if __name__ == "__main__":
    main()
