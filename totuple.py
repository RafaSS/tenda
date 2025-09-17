import csv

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
    return tuple(valores)

# ===== Exemplo de uso =====
arquivo = "temp.csv"  # coloque o nome do seu CSV aqui
resultado = csv_para_tuple(arquivo, coluna=0)  # pega a primeira coluna
print(resultado)
