from gui import ChatbotGUI, create_root_window
from env_config import load_env_file

if __name__ == "__main__":
    load_env_file()
    root = create_root_window()
    app = ChatbotGUI(root)
    root.mainloop()