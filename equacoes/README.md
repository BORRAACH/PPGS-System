# Equações do sistema

Documentos que explicam as equações modeladas no PPGS System. Cada um tem a sua
pasta, com o LaTeX, o PDF e tudo o que é preciso para refazê-lo.

| Documento | Código que ele explica |
|---|---|
| [Probabilidade de aceitar uma entrega](probabilidade-entrega/probabilidade-entrega.pdf) | `services/probabilidadeEntrega.py` |

## Refazer um documento

Na raiz do projeto:

```sh
# 1. Números, tabelas e figuras, com o código real do modelo (usa rsvg-convert, da librsvg)
.venv/bin/python equacoes/probabilidade-entrega/gerar.py

# 2. O PDF, sem precisar de LaTeX (usa o Firefox)
python3 equacoes/ferramentas/montar_pdf.py equacoes/probabilidade-entrega/probabilidade-entrega.tex
```

O `.tex` é LaTeX comum: quem tiver uma instalação pode compilá-lo com
`pdflatex`, duas vezes, dentro da pasta do documento. O PDF guardado aqui foi
feito pelo passo 2, e a compilação com `pdflatex` ainda não foi testada.

`gerar.py --medir` mede a cidade de novo, com a localização da pizzaria definida
na tela Rede. **Atenção:** os mapas e `dados/bairros.csv` são centrados nesse
ponto. Com o endereço exato, quem receber esses arquivos consegue descobri-lo.

Depois de mudar os dados ou o modelo, releia o texto: as tabelas e os números
principais se atualizam sozinhos, mas as frases que os comentam não.

## Novo documento

Crie uma pasta com o nome do assunto e, dentro dela, o `.tex`, `dados/`,
`figuras/` e `tabelas/`. As figuras são salvas em `.svg` (para o montador) e em
`.pdf` (para o LaTeX). O montador entende os comandos usados no documento acima e
avisa quando encontra um que não conhece.
