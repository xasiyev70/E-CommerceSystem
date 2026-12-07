import os
import gradio as gr
from exceptions.customExceptions import EcommerceError
from repostories.jsonRepo import JsonRepository
from services.authService import AuthService

auth = AuthService(JsonRepository(os.path.join(os.path.dirname(__file__), "database", "users.json")))


def login(gmail, password):
    try:
        user = auth.login(gmail, password)
        return f"✅ {user.get_dashboard()}"
    except EcommerceError as e:
        return f"error {e.message}"


def register(name, surname, gmail, password, confirm):
    try:
        auth.register(name, surname, gmail, password, confirm)
        return "✅ Qeydiyyat uğurludur, indi daxil ola bilərsiniz"
    except EcommerceError as e:
        return f"error {e.message}"


with gr.Blocks(theme=gr.themes.Soft(primary_hue="indigo"), title="E-Commerce") as demo:
    gr.Markdown("# 🛍️ E-Commerce")
    with gr.Tab("Giriş"):
        l_gmail = gr.Textbox(label="Gmail")
        l_pass = gr.Textbox(label="Password", type="password")
        l_out = gr.Markdown()
        gr.Button("Daxil ol", variant="primary").click(login, [l_gmail, l_pass], l_out)
    with gr.Tab("Qeydiyyat"):
        r_name = gr.Textbox(label="Ad")
        r_surname = gr.Textbox(label="Soyad")
        r_gmail = gr.Textbox(label="Gmail")
        r_pass = gr.Textbox(label="Password", type="password")
        r_conf = gr.Textbox(label="Confirm password", type="password")
        r_out = gr.Markdown()
        gr.Button("Qeydiyyatdan keç", variant="primary").click(
            register, [r_name, r_surname, r_gmail, r_pass, r_conf], r_out)