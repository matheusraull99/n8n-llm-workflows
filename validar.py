# -*- coding: utf-8 -*-
"""Valida os exports de workflow n8n da pasta workflows/.

Checagens por arquivo:
  1. JSON parseia sem erro
  2. Campos obrigatorios no topo: name, nodes, connections
  3. Todo node tem id, name, type, typeVersion, position, parameters
  4. IDs de node unicos dentro do workflow
  5. Nomes de node unicos (connections referenciam por nome)
  6. connections: toda origem e todo destino referenciam nodes existentes
  7. position e uma lista [x, y] numerica

Uso: python validar.py
Sai com codigo 1 se qualquer workflow falhar.
"""
import json
import sys
from pathlib import Path

PASTA = Path(__file__).parent / "workflows"

CAMPOS_TOPO = ("name", "nodes", "connections")
CAMPOS_NODE = ("id", "name", "type", "typeVersion", "position", "parameters")


def validar_arquivo(caminho: Path) -> list[str]:
    erros: list[str] = []

    # 1. parse
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"JSON invalido: {e}"]

    if not isinstance(dados, dict):
        return ["raiz do JSON nao e um objeto"]

    # 2. campos obrigatorios no topo
    for campo in CAMPOS_TOPO:
        if campo not in dados:
            erros.append(f"campo obrigatorio ausente no topo: '{campo}'")
    if erros:
        return erros

    nodes = dados["nodes"]
    connections = dados["connections"]

    if not isinstance(nodes, list) or not nodes:
        return ["'nodes' deve ser uma lista nao vazia"]
    if not isinstance(connections, dict):
        return ["'connections' deve ser um objeto"]

    ids_vistos: set[str] = set()
    nomes_vistos: set[str] = set()

    for i, node in enumerate(nodes):
        rotulo = f"node[{i}]" + (f" ('{node.get('name')}')" if isinstance(node, dict) and node.get("name") else "")
        if not isinstance(node, dict):
            erros.append(f"{rotulo}: nao e um objeto")
            continue

        # 3. campos obrigatorios do node
        for campo in CAMPOS_NODE:
            if campo not in node:
                erros.append(f"{rotulo}: campo obrigatorio ausente '{campo}'")

        # 4. ids unicos
        nid = node.get("id")
        if nid is not None:
            if nid in ids_vistos:
                erros.append(f"{rotulo}: id duplicado '{nid}'")
            ids_vistos.add(nid)

        # 5. nomes unicos
        nome = node.get("name")
        if nome is not None:
            if nome in nomes_vistos:
                erros.append(f"{rotulo}: nome duplicado '{nome}'")
            nomes_vistos.add(nome)

        # 7. position numerica [x, y]
        pos = node.get("position")
        if pos is not None:
            if (
                not isinstance(pos, list)
                or len(pos) != 2
                or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in pos)
            ):
                erros.append(f"{rotulo}: position invalida (esperado [x, y] numerico): {pos!r}")

    # 6. connections referenciam nodes existentes
    for origem, tipos in connections.items():
        if origem not in nomes_vistos:
            erros.append(f"connections: origem '{origem}' nao corresponde a nenhum node")
        if not isinstance(tipos, dict):
            erros.append(f"connections['{origem}']: deve ser um objeto")
            continue
        for tipo_conexao, saidas in tipos.items():
            if not isinstance(saidas, list):
                erros.append(f"connections['{origem}']['{tipo_conexao}']: deve ser uma lista")
                continue
            for idx_saida, destinos in enumerate(saidas):
                if not isinstance(destinos, list):
                    erros.append(
                        f"connections['{origem}']['{tipo_conexao}'][{idx_saida}]: deve ser uma lista"
                    )
                    continue
                for destino in destinos:
                    if not isinstance(destino, dict) or "node" not in destino:
                        erros.append(
                            f"connections['{origem}']['{tipo_conexao}'][{idx_saida}]: destino sem campo 'node'"
                        )
                        continue
                    if destino["node"] not in nomes_vistos:
                        erros.append(
                            f"connections['{origem}']: destino '{destino['node']}' nao corresponde a nenhum node"
                        )

    return erros


def main() -> int:
    arquivos = sorted(PASTA.glob("*.json"))
    if not arquivos:
        print(f"Nenhum JSON encontrado em {PASTA}")
        return 1

    houve_falha = False
    for caminho in arquivos:
        erros = validar_arquivo(caminho)
        if erros:
            houve_falha = True
            print(f"[FALHOU] {caminho.name}")
            for e in erros:
                print(f"    - {e}")
        else:
            dados = json.loads(caminho.read_text(encoding="utf-8"))
            print(f"[OK]     {caminho.name}  ({len(dados['nodes'])} nodes, {len(dados['connections'])} conexoes)")

    print()
    if houve_falha:
        print("Resultado: FALHA — corrija os erros acima.")
        return 1
    print(f"Resultado: {len(arquivos)}/{len(arquivos)} workflows validos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
