# Celeiro Natalino 2027 — v2

Celeiro (estábulo de presépio) modular para impressão 3D, em **8 peças** com encaixes por **pinos quadrados**.
Pensado para **Bambu Lab A1**, **PLA**, bico **0,4 mm**.

![Projeto](imagens/projeto/1_frente_direita.png)

## Novidades da v2

![Ajustes v2](imagens/ajustes_v2.png)

- **Parede de fundo (02)** e **parede esquerda (03)** agora são **ripadas dos dois lados**
  (sulcos de 0,8 mm × 0,6 mm a cada 8 mm, alinhados com os de dentro). Paredes continuam com 5 mm.
- **Pinos dos telhados e da cumeeira** mais longos: **2,0 → 2,5 mm** (parte reta 1,5 → 2,0 mm).
  Furos 2,5 → 3,0 mm de profundidade. **Telhado continua com 4 mm**; pele acima do furo: 1,0 mm.
- Peças alteradas: 02, 03, 04, 06, 07, 08. Base (01) e cerca (05) iguais à v1.

## Peças (`stl/`)

| Nº | Peça |
|----|------|
| 01 | Base |
| 02 | Parede Fundo (ripada nos dois lados) |
| 03 | Parede Esquerda (ripada nos dois lados) |
| 04 | Fachada Frontal |
| 05 | Cerca Lateral |
| 06 | Telhado Esquerdo |
| 07 | Cumeeira Curva |
| 08 | Telhado Direito |

Os STL já estão **na orientação de impressão**. `stl/mats.json` guarda as matrizes para remontar as peças na posição final.

## Encaixes

- Pinos quadrados P3 (3×3 mm) e P4 (4×4 mm)
- Folga de **0,16 mm por lado**, chanfro de 0,5 mm na ponta do pino e 0,4 mm na boca do furo
- 0,5 mm de sobra no fundo do furo, para a peça sempre assentar
- Os pinos que ficam no ar na impressão precisam de **suporte**

Antes de imprimir tudo, imprima o teste de folga em `teste_de_folga/`.

## Ordem de montagem

1. Encaixe a parede esquerda (03) e a cerca (05) na parede de fundo (02)
2. Feche o quadro com a fachada frontal (04)
3. Desça o quadro inteiro sobre a base (01)
4. Coloque a cumeeira (07)
5. Coloque os telhados (06 e 08)

Manual completo: [`manual/Manual_de_Montagem_Celeiro_Natalino.pdf`](manual/Manual_de_Montagem_Celeiro_Natalino.pdf)

## Testes feitos (montagem virtual)

- 31/31 pinos com folga de 0,16 mm por lado
- Nenhuma interferência entre peças
- Sequência de montagem verificada
- Parede mínima ao redor dos furos: 2,7 mm

## Código (`modelo/` e `testes/`)

Modelo paramétrico em Python com Blender (`bpy`), medidas em mm.

```bash
# gerar os STL (padrão: pasta stl/)
python modelo/exportar_stl.py            # ou: SAIDA=outra_pasta/ python modelo/exportar_stl.py

# testes de encaixe
python testes/montagem_teste.py          # interferência e folga pino x furo
python testes/t3_sequencia.py            # sequência de montagem
python testes/interferencia_amostra.py   # interferência por amostragem
```

Requer o módulo `bpy` (Blender como módulo Python: `pip install bpy`).

## Sobre o projeto

Modelo paramétrico desenvolvido em Python + Blender (`bpy`), com foco em printabilidade na Bambu Lab A1.

O processo de design, ajustes de folga, ripas e otimização das peças foi feito de forma iterativa com auxílio do **Grok** (para geração e refinamento de ideias, análise de encaixes e sugestões de melhorias estruturais).
