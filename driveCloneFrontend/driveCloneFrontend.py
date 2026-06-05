import reflex as rx
import httpx
from rxconfig import config

apiUrl = "http://127.0.0.1:8001"


class State(rx.State):
    username: str = ""
    loggedIn: bool = False
    files: list[dict] = []
    loading: bool = False
    selected: list[str] = []
    deleting: bool = False

    def setUsername(self, username: str):
        self.username = username

    async def login(self):
        if self.username:
            self.loggedIn = True
            await self.loadFiles()

    async def loadFiles(self):
        self.loading = True
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{apiUrl}/files", params={"username": self.username})
            if response.status_code == 200:
                self.files = response.json()
        self.loading = False

    def logout(self):
        self.loggedIn = False
        self.username = ""
        self.files = []
        self.selected = []
        self.deleting = False

    async def uploadFiles(self, files: list[rx.UploadFile]):
        async with httpx.AsyncClient() as client:
            for file in files:
                await client.post(
                    f"{apiUrl}/upload",
                    data={"username": self.username},
                    files={"file": (file.filename, await file.read(), file.content_type)},
                )
        await self.loadFiles()
        return rx.clear_selected_files("file_upload")

    def toggleDeleting(self):
        self.deleting = not self.deleting
        self.selected = []

    def toggleSelect(self, filename: str, checked: bool):
        if checked:
            self.selected.append(filename)
        else:
            self.selected = [f for f in self.selected if f != filename]

    async def deleteSelected(self):
        async with httpx.AsyncClient() as client:
            for filename in self.selected:
                await client.get(f"{apiUrl}/delete/{filename}")
        self.selected = []
        self.deleting = False
        await self.loadFiles()


def fileRow(file: dict):
    return rx.hstack(
        rx.cond(
            State.deleting,
            rx.checkbox(
                checked=State.selected.contains(file["file"]),
                on_change=lambda checked: State.toggleSelect(file["file"], checked),
            ),
            rx.fragment(),
        ),
        rx.link(
            file["file"],
            href=f"{apiUrl}/download/{file['file']}",
        ),
        width="100%",
        spacing="3",
    )


def loginMenu():
    return rx.center(
        rx.vstack(
            rx.heading("Drive"),
            rx.input(
                placeholder="Username",
                on_change=State.setUsername,
                value=State.username,
            ),
            rx.button(
                "Login",
                on_click=State.login,
                is_disabled=~(State.username != ""),
            ),
            spacing="4",
            width="300px",
        )
    )


def filesPage():
    return rx.center(
        rx.vstack(
            rx.heading(f"Files for {State.username}"),
            rx.hstack(
                rx.cond(
                    State.deleting,
                    rx.hstack(
                        rx.button(
                            "Cancel",
                            on_click=State.toggleDeleting,
                        ),
                        rx.button(
                            "Confirm delete",
                            on_click=State.deleteSelected,
                            color_scheme="red",
                            is_disabled=State.selected.length() == 0,
                        ),
                        spacing="3",
                    ),
                    rx.button(
                        "Delete",
                        on_click=State.toggleDeleting,
                        color_scheme="red",
                    ),
                ),
                rx.button("Logout", on_click=State.logout),
                spacing="3",
                width="100%",
            ),
            rx.upload(
                rx.text("Drag and drop files here or click to select files"),
                id="file_upload",
                border="1px dashed gray",
                padding="2em",
                width="100%",
                on_drop=State.uploadFiles,
            ),
            rx.cond(
                State.files.length() > 0,
                rx.vstack(
                    rx.foreach(State.files, fileRow),
                    width="100%",
                ),
                rx.text("No files found"),
            ),
            spacing="4",
            width="500px",
        )
    )


def index():
    return rx.cond(State.loggedIn, filesPage(), loginMenu())


app = rx.App()
app.add_page(index)