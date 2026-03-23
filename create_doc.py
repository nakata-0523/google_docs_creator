import os
import webbrowser
import tkinter as tk
from tkinter import messagebox, scrolledtext
from typing import Optional, Tuple

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# ===== 設定 =====
SCOPES = [
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/drive",
]
CREDENTIALS_FILE = "credentials.json"
TOKEN_FILE = "token.json"


# ===== 認証処理 =====
def authenticate() -> Credentials:
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("🔄 トークンを更新中...")
            creds.refresh(Request())
        else:
            print("🔐 ブラウザで認証を行ってください...")
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE, SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())
        print("✅ 認証成功！\n")

    return creds


# ===== 新規ドキュメント作成 =====
def create_document(docs_service, title: str) -> str:
    document = docs_service.documents().create(
        body={"title": title}
    ).execute()

    doc_id = document.get("documentId")
    print("📄 ドキュメント作成完了！")
    print(f"   タイトル : {title}")
    print(f"   ID       : {doc_id}")
    print(f"   URL      : https://docs.google.com/document/d/{doc_id}/edit")
    return doc_id


# ===== テキスト挿入 =====
def insert_text(docs_service, doc_id: str, text: str) -> None:
    requests = [
        {
            "insertText": {
                "location": {"index": 1},
                "text": text,
            }
        }
    ]

    docs_service.documents().batchUpdate(
        documentId=doc_id,
        body={"requests": requests},
    ).execute()

    print("✏️ テキスト挿入完了！")


# ===== GUI入力 =====
def get_user_input_gui() -> Tuple[Optional[str], Optional[str]]:
    result = {"title": None, "body": None}

    root = tk.Tk()
    root.title("Google Docs 作成")
    root.geometry("700x520")
    root.minsize(600, 450)

    title_label = tk.Label(
        root,
        text="Googleドキュメントに入力する内容を指定してください",
        font=("Helvetica", 14, "bold")
    )
    title_label.pack(pady=(15, 10))

    frame_title = tk.Frame(root)
    frame_title.pack(fill="x", padx=20)

    label_doc_title = tk.Label(frame_title, text="タイトル", font=("Helvetica", 11))
    label_doc_title.pack(anchor="w")

    entry_title = tk.Entry(frame_title, font=("Helvetica", 12))
    entry_title.pack(fill="x", pady=(5, 15))
    entry_title.insert(0, "無題のドキュメント")

    frame_body = tk.Frame(root)
    frame_body.pack(fill="both", expand=True, padx=20)

    label_body = tk.Label(frame_body, text="本文", font=("Helvetica", 11))
    label_body.pack(anchor="w")

    text_body = scrolledtext.ScrolledText(
        frame_body,
        wrap=tk.WORD,
        font=("Helvetica", 12),
        height=18
    )
    text_body.pack(fill="both", expand=True, pady=(5, 15))

    button_frame = tk.Frame(root)
    button_frame.pack(pady=(0, 20))

    def on_submit():
        title = entry_title.get().strip()
        body = text_body.get("1.0", tk.END).strip()

        if not title:
            title = "無題のドキュメント"

        if not body:
            messagebox.showwarning("入力エラー", "本文を入力してください。")
            return

        result["title"] = title
        result["body"] = body
        root.destroy()

    def on_cancel():
        if messagebox.askyesno("確認", "入力をキャンセルしますか？"):
            root.destroy()

    btn_submit = tk.Button(
        button_frame,
        text="Googleドキュメントを作成",
        command=on_submit,
        width=24,
        height=2,
        bg="#4285F4",
        fg="white",
        font=("Helvetica", 11, "bold")
    )
    btn_submit.pack(side="left", padx=10)

    btn_cancel = tk.Button(
        button_frame,
        text="キャンセル",
        command=on_cancel,
        width=12,
        height=2,
        font=("Helvetica", 11)
    )
    btn_cancel.pack(side="left", padx=10)

    root.mainloop()

    return result["title"], result["body"]


# ===== 完了ダイアログ =====
def show_result_gui(title: str, url: str) -> None:
    root = tk.Tk()
    root.withdraw()

    messagebox.showinfo(
        "作成完了",
        f"Googleドキュメントの作成が完了しました。\n\n"
        f"タイトル: {title}\n\n"
        f"ブラウザで自動的に開きました。\n\n"
        f"URL:\n{url}"
    )

    root.destroy()


# ===== ブラウザで開く =====
def open_document_in_browser(url: str) -> None:
    try:
        webbrowser.open_new_tab(url)
        print("🌐 ブラウザでGoogleドキュメントを開きました。")
    except Exception as e:
        print(f"⚠️ ブラウザを自動で開けませんでした: {e}")


# ===== メイン =====
def main():
    try:
        print("=" * 55)
        print("  📝 Google Docs ドキュメント作成ツール")
        print("=" * 55)

        # ① GUIで入力
        title, body = get_user_input_gui()

        if not title or not body:
            print("⚠️ キャンセルされました。")
            return

        # ② 認証
        creds = authenticate()
        docs_service = build("docs", "v1", credentials=creds)

        # ③ ドキュメント作成
        print("\n📌 ドキュメントを作成中...")
        doc_id = create_document(docs_service, title)

        # ④ 本文挿入
        print("\n📌 テキストを挿入中...")
        insert_text(docs_service, doc_id, body)

        url = f"https://docs.google.com/document/d/{doc_id}/edit"

        print("\n" + "=" * 55)
        print("🎉 完成しました！")
        print(f"タイトル: {title}")
        print("GoogleドキュメントURL:")
        print(url)
        print("=" * 55)

        # ⑤ 作成後に自動でブラウザを開く
        open_document_in_browser(url)

        # ⑥ 完了ダイアログ
        show_result_gui(title, url)

    except HttpError as e:
        print(f"\n❌ APIエラー: {e}")
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("APIエラー", str(e))
        root.destroy()

    except Exception as e:
        print(f"\n❌ エラー: {e}")
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("エラー", str(e))
        root.destroy()


if __name__ == "__main__":
    main()
