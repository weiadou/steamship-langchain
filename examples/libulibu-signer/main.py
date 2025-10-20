import os

from steamship import Steamship

from steamship_langchain.file_loaders import LibulibuFileLoader
from steamship_langchain.tools import HmacURLSigner

SECRET = os.getenv("LIBULIBU_SIGN_SECRET", "change-me")
URL = os.getenv("LIBULIBU_DEMO_URL", "https://example.com/")


def run():
    with Steamship.temporary_workspace() as client:
        signer = HmacURLSigner(secret=SECRET, expires_in_seconds=3600)
        loader = LibulibuFileLoader(
            client=client,
            signer=signer,
            allowed_extensions={".zip", ".rar", ".7z", ".mp4", ".mp3", ".pdf"},
        )
        files = loader.load(URL)
        f = files[0]
        f.refresh()
        print(f"Imported file handle: {f.handle}")
        print("Signed download links:")
        for tag in f.tags:
            if tag.kind == "encrypted-download":
                print(tag.value.get("signed_url"))


if __name__ == "__main__":
    run()
