# play_upload.py
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
import time
import os
import http.client
import csv
# ===== Configurações =====
ips = ["100.64.5.223"]

ports = [80, 1881]  # portas a testar

credentials = [
    ("admin", "admin"),
    ("tendaxpon", "XPON#TDWLD"),
    ("Infornet", "1Nf@rn3t2900"),
]

arquivo = "temp.csv"  # coloque o nome do seu CSV aqui

out_dir = "results"
headless = False
wait_after_login = 2.0
timeout_ms = 10000

# Arquivos de upgrade
file_0_1 = r"C:\temp\arquivo1.tar"
file_0_0 = r"C:\temp\arquivo2.tar"
file_0_3 = r"C:\temp\arquivo3.tar"


os.makedirs(out_dir, exist_ok=True)

def csv_para_tuple(caminho_csv, coluna=0):
    """
    Converte uma coluna de um arquivo CSV em tuple.

    :param caminho_csv: Caminho do arquivo CSV
    :param coluna: Índice da coluna desejada (padrão = 0)
    :return: tuple com os valores da coluna
    """
    valores = []
    with open(caminho_csv, newline='', encoding='utf-8') as csvfile:
        leitor = csv.reader(csvfile)
        for linha in leitor:
            if len(linha) > coluna:  # garante que a coluna existe
                valores.append(linha[coluna].strip())
    return valores

def save_file(path, content):
    with open(path, "w", encoding="utf-8", errors="replace") as f:
        f.write(content or "")
    return path


def build_body(file_path):
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Arquivo não encontrado: {file_path}")
    file_name = os.path.basename(file_path)
    boundary = "----geckoformboundaryf6993a59f11ea1f6934ae623d0866a0f"
    crlf = "\r\n"
    with open(file_path, "rb") as f:
        file_bytes = f.read()
    part_header = (
        f"--{boundary}{crlf}"
        f'Content-Disposition: form-data; name="binary"; filename="{file_name}"{crlf}'
        f"Content-Type: application/octet-stream{crlf}{crlf}"
    ).encode("ascii")
    part_footer = f"{crlf}--{boundary}--{crlf}".encode("ascii")
    body = part_header + file_bytes + part_footer
    return body, boundary


with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=headless, args=["--no-sandbox", "--disable-dev-shm-usage"]
    )
    context = browser.new_context()
    page = context.new_page()

    for ip in ips:
        print("\n=== Processando:", ip, "===")
        logged_in = False
        used_cred = None
        used_port = None

        for port in ports:
            login_page = f"http://{ip}:{port}/admin/login.asp"

            try:
                try:
                    page.goto(login_page, timeout=timeout_ms)
                except PWTimeout:
                    print(f"[{ip}:{port}] Timeout ao abrir {login_page}.")
                    continue
                except Exception as e:
                    print(f"[{ip}:{port}] Erro ao abrir página de login: {e}.")
                    continue

                # ===== tenta múltiplos pares de login/senha =====
                for username, password in credentials:
                    page.goto(login_page, timeout=timeout_ms)
                    print(f"[{ip}:{port}] Tentando login com {username}:{password}...")

                    def try_fill_and_submit():
                        selectors = [
                            ("input[name='username']", "input[name='password']"),
                            ("#username", "#password"),
                            ("input#username", "input#password"),
                            ("input[type='text']", "input[type='password']"),
                            ("input[name='user']", "input[name='pass']"),
                        ]
                        for user_sel, pass_sel in selectors:
                            try:
                                if (
                                    page.locator(user_sel).count()
                                    and page.locator(pass_sel).count()
                                ):
                                    page.locator(user_sel).fill(username, timeout=2000)
                                    page.locator(pass_sel).type(password, delay=80)
                                    if page.locator("button[type='submit']").count():
                                        page.locator(
                                            "button[type='submit']"
                                        ).first.click()
                                    elif page.locator("input[type='submit']").count():
                                        page.locator(
                                            "input[type='submit']"
                                        ).first.click()
                                    else:
                                        page.locator(pass_sel).press("Enter")
                                    return True
                            except Exception:
                                continue
                        return False

                    submitted = try_fill_and_submit()
                    if not submitted:
                        try:
                            page.fill("input[name='username']", username, timeout=2000)
                            page.fill("input[name='password']", password, timeout=2000)
                            page.press("input[name='password']", "Enter")
                        except Exception:
                            pass

                    time.sleep(wait_after_login)

                    current_url = page.url
                    html = page.content()

                    if (
                        "/boaform/admin/formLogin" in current_url
                        or "ERROR: invalid username!" in html
                    ):
                        print(f"[{ip}:{port}] Login falhou com {username}:{password}.")
                        continue
                    else:
                        print(
                            f"[{ip}:{port}] Login bem-sucedido com {username}:{password}."
                        )
                        logged_in = True
                        used_cred = (username, password)
                        used_port = port
                        break  # credenciais OK

                if logged_in:
                    break  # porta OK

            except Exception as e:
                print(f"[{ip}:{port}] Erro geral: {e}")

        if not logged_in:
            print(f"[{ip}] Nenhum login funcionou em nenhuma porta, pulando.")
            continue

        # ==== checa versão em status.asp ====
        version_found = None
        try:
            page.goto(f"http://{ip}:{used_port}/status.asp", timeout=timeout_ms)
            status_html = page.content()
            save_file(
                os.path.join(out_dir, f"status_{ip.replace('.', '_')}.html"),
                status_html,
            )

            if "1.1.5" in status_html:
                version_found = "1.1.5"
            elif "2.0.0" in status_html:
                version_found = "2.0.0"
            elif "2.0.3" in status_html:
                version_found = "2.0.3"

            if version_found:
                print(f"[{ip}:{used_port}] Versão encontrada: {version_found}")
            else:
                print(f"[{ip}:{used_port}] Nenhuma versão conhecida encontrada.")

        except Exception as e:
            print(f"[{ip}:{used_port}] Erro ao acessar status.asp: {e}")

        # ==== decide qual arquivo usar ====
        if version_found == "2.0.0":
            file_to_use = file_0_3
            print(f"[{ip}:{used_port}] Usando arquivo3.tar para upgrade.")
        elif version_found == "1.1.5":
            file_to_use = file_0_0
            print(f"[{ip}:{used_port}] Usando arquivo2.tar para upgrade.")
        else:
            continue

        body, boundary = build_body(file_to_use)

        # ===== envia o arquivo =====
        try:
            conn = http.client.HTTPConnection(ip, used_port, timeout=30)
            headers = {
                "User-Agent": "Mozilla/5.0",
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "Content-Length": str(len(body)),
                "Referer": f"http://{ip}:{used_port}/upgrade.asp?v=12345",
            }
            conn.request(
                "POST", "/boaform/admin/formUpload", body=body, headers=headers
            )
            resp = conn.getresponse()
            data = resp.read().decode(errors="ignore")
            conn.close()
            upload_path = save_file(
                os.path.join(out_dir, f"upload_{ip.replace('.', '_')}.html"), data
            )
            print(
                f"[OK] Upload para {ip}:{used_port} concluído. Status {resp.status} {resp.reason}"
            )
        except Exception as e:
            print(f"[X] Falha ao enviar para {ip}:{used_port}: {e}")

    page.close()
    context.close()
    browser.close()

print("\nConcluído. Verifique a pasta 'results' para os HTMLs gerados.")
