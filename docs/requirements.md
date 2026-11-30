# Requisitos e rastreabilidade

Levantamento inicial em 25/11/2026, atualizado na Etapa 10.
A fonte de verdade é a especificação de duas páginas, lida integralmente e
conferida visualmente.
As páginas abaixo são as páginas físicas do PDF, contadas a partir de 1.

## Fontes consultadas

| Código | Fonte | Armazenamento local e escopo da leitura |
|---|---|---|
| E | [Especificação oficial](https://drive.google.com/file/d/1JsPPJdiPAcjzo6NnVNN6LbLqCtfxAi-2/view) | docs/references/Especificacao_do_Trabalho_Pratico.pdf; pp. 1–2 completas |
| F | [Figure1.png](https://drive.google.com/file/d/19Njv37QERAqe_0tCCcmtF5CRKtFbHt2i/view) | data/raw/Figure1.png; imagem completa, 707 × 867, RGB |
| T | [Imagens.rar](https://drive.google.com/file/d/1wpg772GTR1Fi7yTv6XlaQtItMfAbkpus/view) | docs/references/Imagens.rar; dois arquivos extraídos em data/test_images/ |
| A | [Tomas et al., CONTENT 2011](https://drive.google.com/file/d/1k4asY3dHNmMccDb6B3ncohwbzxR5YTz_/view) | docs/references/content_2011_2_30_60024.pdf; quatro páginas, paginação impressa 34–37 |
| S | [Slides da disciplina](https://drive.google.com/file/d/1PidiE0T_w8pcDObM0srGZbg6xOGspKg_/view) | docs/references/PDI2026.2.pdf; 465 páginas; seleção relevante listada abaixo |
| N | [Registro no Notion](https://app.notion.com/p/3e6c15ab763481aeaffee12fe799b0ef) | consulta somente de leitura; último ajuste indicado: 22/11/2026 |
| U | Instruções do usuário para o projeto | requisitos adicionais de engenharia, restrições e autorizações por etapa |

Originais e derivados locais não devem ser publicados, mesmo neste repositório privado.

## Exigências oficiais

As Etapas 9 e 10 verificaram R01–R12 no escopo da Figure1.png e dos anexos.
Duas execuções do zero produziram saídas idênticas à referência da Etapa 8.
A Etapa 10 preparou o relatório preliminar, o código, os áudios e os materiais
de defesa. Os estados de R13–R23 distinguem preparação, escuta, revisão
acadêmica e cumprimento de obrigações de entrega ou apresentação.
[Relatório da Etapa 9](development_reports/09_integrated_validation.md)

| ID | Obrigação verificável | Origem | Estado | Evidência disponível na Etapa 10 |
|---|---|---|---|---|
| R01 | Correlação genérica bidimensional, não normalizada, com máscara arbitrária | E p. 1, §2, Requisito 1 | Implementado e validado | Máscaras quadradas, retangulares, pares, ímpares, negativas e fracionárias conferidas por oráculos manuais em `test_correlation.py`. |
| R02 | Correlação do zero no domínio espacial | E p. 1, Requisito 1 | Implementado e validado | Quatro laços em `src/correlation.py`, sem inversão. O teste integrado observa nove chamadas por meio dos filtros espaciais com as máscaras esperadas. |
| R03 | Zero padding e preservação das dimensões | E p. 1, Requisito 1 | Implementado e validado | Forma, âncora, centro, bordas e cantos verificados na suíte e nos anexos. |
| R04 | Testar a correlação nas imagens anexas | E p. 1, final do Requisito 1 | Validado nos anexos oficiais | Sete máscaras em cada uma das duas imagens nos 14 ensaios executados na Etapa 3. Os hashes dos anexos foram reconferidos na Etapa 9. [Relatório 03](development_reports/03_correlation_tests.md) |
| R05 | Isolar automaticamente Normal, Still e VSD | E p. 1, Requisito 2, item 1 | Implementado e validado | As três ROIs da execução integrada coincidiram pixel a pixel com as da Etapa 4. `detected_rois.png` e `metadata.json` registram ordem e caixas. |
| R06 | Eliminar automaticamente a grade | E p. 1, Requisito 2, item 2 | Implementado e validado | Máscaras de grade e rasters limpos iguais aos da Etapa 5. Cruzamentos são preservados nos pontos verificados. |
| R07 | Remover eixos, escalas, marcas, textos e anotações | E p. 1, Requisito 2, item 2 | Implementado e validado | Camadas em `raster.npz`, `masks_and_filters.png` e limpeza idêntica à Etapa 5. Cada régua temporal RGB é preservada separadamente. |
| R08 | Aplicar filtros espaciais via correlação própria | E p. 1, Requisito 2, item 3 | Implementado e validado | Gaussiano 3 × 3 e Sobel após suavização para os três painéis. Zero mudança de suporte a 0,5. Respostas assinadas e magnitude coincidem com a Etapa 6. |
| R09 | Ler o eixo horizontal e mapear a duração | E p. 1, Requisito 2, item 4 | Implementado e validado | 33 rótulos aceitos, 11 por painel. Duração de 0,500 s e resíduo absoluto máximo de 0,6862 ms. |
| R10 | Mapear pixels para tempo e reamostrar/interpolar | E p. 1, Requisito 2, item 4 | Implementado e validado | Três séries float64 de 2.500 amostras a 5.000 Hz. Índices de extensão de borda anotados e trajetórias coincidentes com as da Etapa 7. |
| R11 | Áudio PCM de 16 bits, mono, 5.000 amostras/s | E p. 1, Requisito 2, item 4 | Implementado e validado | Cabeçalhos RIFF PCM, little-endian, 2.500 frames, 0,500 s e igualdade dos 7.500 códigos relidos. |
| R12 | Salvar automaticamente os três WAVs com os nomes especificados | E p. 1, Requisito 2, item 5 | Implementado e validado | `main.py` gera três arquivos distintos em `outputs/audio/` a partir do PNG original. |
| R13 | Entregar código comentado e organizado | E p. 2, §3, item 1 | Código preparado. Submissão pendente. | Arquivos versionados de execução e teste copiados seletivamente para codigo_fonte/. Conteúdo compatível com a Etapa 9 e instruções locais de instalação e posicionamento da Figure1.png. |
| R14 | Descrever os algoritmos e as máscaras no relatório | E p. 2, §3, item 2 | Relatório local finalizado; entrega pendente | Seção 2 do PDF A4 final descreve algoritmos, máscaras, pseudocódigo e decisões. A capa identifica curso, aluno e professor. |
| R15 | Incluir original e intermediários no relatório | E p. 2, §3, item 2 | Relatório local finalizado; entrega pendente | Relatório inclui imagem oficial, ROIs, grade, eixos, anotações, traçados, respostas dos filtros, réguas e trajetórias. Os materiais restritos permanecem locais. |
| R16 | Comparar formas de onda e resposta audível | E p. 2, §3, item 2 | Comparação quantitativa e escuta humana registradas; entrega pendente | Seção 3.8 compara ondas, energia e espectro; §3.8.1 registra a escuta relatada por Vinícius Mangueira Trajano Rodrigues. Os três WAVs tocaram, com batimentos percebidos, diferenças parcialmente distinguidas, sem ruídos ou distorções notados e sem distinção de maior intensidade. A análise assistida por IA da Etapa 9 permanece separada. |
| R17 | Entregar os três WAVs | E p. 2, §3, item 3 | WAVs preparados e verificados. Entrega pendente. | normal.wav, still.wav e vsd.wav foram relidos e comparados com 7.500 códigos PCM e as referências SHA-256. Há cópias no pacote local. |
| R18 | Equipe de até cinco e envio dos nomes até 16/11/2026 | E p. 2, Observação 1 | Autor da capa confirmado; envio anterior a confirmar | O usuário confirmou apenas Vinícius Mangueira Trajano Rodrigues na capa. O registro do e-mail de composição da equipe previsto até 16/11/2026 não foi apresentado. |
| R19 | Apresentar no horário da equipe e entregar relatório impresso | E p. 2, Observação 2 | Apresentação e entrega impressa pendentes | PDF final A4, guia de defesa e roteiro adaptável preparados. Horário, apresentação, impressão e entrega em sala dependem da equipe. |
| R20 | Enviar PDF e código até a primeira aula de apresentação | E p. 2, Observação 2 | PDF final e código preparados; submissão pendente | Pacote local atualizado e verificado. Confirmar o canal e o início da primeira aula de apresentações. O envio de PDF e código ainda precisa ocorrer. |
| R21 | Relatório com introdução, materiais e métodos, resultados, discussão e conclusão | E p. 2, Observação 2 | Cinco seções produzidas no relatório final local | Introdução, materiais e métodos, resultados, discussão e conclusão estão no PDF e no DOCX acadêmicos locais, ambos com 25 páginas A4 na revisão. |
| R22 | Todos conhecem o trabalho e comparecem à apresentação | E p. 2, Observação 3 | Guia preparado. Domínio e presença a confirmar. | Guia separado com 48 perguntas e roteiro de apresentação. O estudo individual e o comparecimento dependem dos integrantes. |
| R23 | Prazo de entrega de 30/11/2026 | E p. 1, cabeçalho | Prazo oficial registrado. Cumprimento a confirmar. | O enunciado indica 30/11/2026. O cumprimento depende da submissão e de seu registro no canal oficial. |


## Restrições adicionais do projeto e decisões propostas

Não atribuir os itens desta seção a frases inexistentes na especificação.

| ID | Regra/decisão | Proveniência |
|---|---|---|
| U01 | Não inverter a máscara; documentar centralização para dimensões pares | U; distinção apoiada por S pp. 285–289 |
| U02 | Sem deep learning ou modelos de IA para extrair as curvas | U |
| U03 | Sem recortes manuais na solução final; não fabricar experimentos | U, coerente com automação de E |
| U04 | Python 3.11, módulos simples, testes e documentação em português | U |
| U05 | A autorização da Etapa 10 cobre a preparação local do relatório, da defesa e do pacote. A submissão, a impressão e a apresentação são ações da equipe. | U |
| U06 | Versionamento atômico, pushes imediatos, repositório privado, originais ignorados | U; AGENTS.md |
| U07 | Explicar eixo vertical invertido, lacunas e limites da resolução | U; necessidade matemática do mapeamento |
| U08 | Produzir relatórios independentes de cada etapa e PDF acadêmico final imprimível | U, complementa R14–R21 |
| U09 | Usar a correlação do grupo para aplicar Gaussiano e Sobel. Preservar máscara original, respostas e contexto temporal em arquivos separados. | U, autorização da Etapa 6 |
| D01 | Adotar âncora (floor(m/2), floor(n/2)) para máscara m × n, índices base zero | adotada na Etapa 2. Em 2 × 2, âncora (1,1) e margem extra acima e à esquerda |
| D02 | Aceitar duas matrizes 2D finitas e usar float64 para produtos, acumulação e saída | adotada na Etapa 2. Imagens RGB serão convertidas ou separadas em canais pelo chamador |
| D03 | Delimitar os painéis por componentes neutros de oito vizinhos e confirmar a distribuição do azul nas colunas | adotada na Etapa 4 após comparação com intensidade, cor, projeções e conectividade de quatro vizinhos |
| D04 | Delimitar a plotagem por projeções; separar a grade neutra e distinguir anotações azuis por geometria e continuidade | adotada na Etapa 5; preserva os pixels originais aceitos e as réguas RGB |
| D05 | Preservar a máscara limpa como representação principal e usar respostas de Gaussiano e Sobel como auxiliares | adotada na Etapa 6 após observar preenchimento de separações, sobretudo no VSD |
| D06 | Conferir os decimais com a progressão da grade e registrar a extensão constante permitida nas bordas em até dois pixels | adotada e testada na Etapa 7 |
| D07 | Aplicar um único ganho positivo aos três sinais relativos, com alvo em 95% do limite PCM positivo, arredondamento para o par em empates e zero preservado | adotada e testada na Etapa 8 |

E proíbe explicitamente funções prontas de correlação. Não lista uma biblioteca
obrigatória nem proíbe integralmente NumPy/OpenCV/Pillow. O uso auxiliar é uma
escolha do projeto, não uma autorização ilimitada para substituir os requisitos.
Gaussiano e Sobel aparecem como **exemplos** em E. Ambos foram estudados e
aplicados pela função própria. Limiarização integra o objetivo de E p. 1.

## Materiais: observações e divergências

F tem curvas azuis, grade/eixos cinza e textos tanto azuis como escuros. Portanto,
selecionar azul isoladamente não remove S1, S2, SM e VSD. As curvas cruzam a
grade; apagar linhas inteiras pode destruir amostras. VSD é mais denso e há
mais de um pixel candidato por coluna. As posições aproximadas dos gráficos
não serão usadas como recortes fixos da solução final.

Leitura visual das escalas: Normal 5,665–6,165 s; Still 1,345–1,845 s;
VSD 1,085–1,585 s. Essas observações independentes são oráculos de avaliação.
A Etapa 7 obteve os mesmos intervalos pela régua e pela grade. A precisão
em x depende da espessura do traço e da grade. A duração lida corresponde
ao trecho exibido, de 0,500 s, enquanto o artigo descreve gravações completas.

A, p. 35 (PDF p. 2), relata aquisição em 8.000 Hz/16 bits/mono e seleção manual
de sístoles. E exige 5.000 Hz e automação: prevalece E. Goertzel e gráficos
tempo–frequência são contexto do artigo, não algoritmos obrigatórios de PDI.
O trabalho reconstrói uma representação visual, não diagnostica pacientes.

N repete 30/11 como prazo e registra agenda antiga em 09/11; confirmar com o
professor dia e horário da apresentação e início da primeira aula. A informação
de equipe 6 consta em N, mas a planilha não foi auditada independentemente.
Não se pode afirmar que o e-mail de inscrição foi enviado.

A pasta completa contém também uma imagem alternativa com 180.796 bytes e
duplicatas nominais de RAR/artigo. Usar a Figure1.png explicitamente indicada
pelo usuário (134.713 bytes); não substituir por variante sem comparação.

## Conteúdos para estudar nos slides

Páginas físicas do PDF: 124–127 (digitalização, amostragem, quantização),
179 e 185 (limiarização), 191–199 (vizinhanças, média, correlação, extensão
por zeros), 201–205 (suavização e Gaussiano), 223–230 (gradientes e Sobel),
273–284 (correlação não normalizada e linearidade), 285–294 (convolução e
diferença para correlação), 391 (intervalos entre amostras), 405–420
(amostragem e exemplos de aliasing). Foram lidas essas passagens relevantes,
não se afirma leitura integral das 465 páginas.

Os exercícios sem extensão dos slides não substituem o zero padding de R03.
A expressão máscaras convolucionais em S p. 226 não muda o operador exigido:
S pp. 227–229 usa correlação no exemplo de Sobel. Não confundir correlação
não normalizada com coeficiente estatístico normalizado (S pp. 260–270).

## Dificuldades e estratégias a validar

| Risco | Estratégia prevista | Limitação a registrar |
|---|---|---|
| Texto azul ligado à curva | contexto geométrico, componentes e continuidade | pode exigir mais de uma heurística clássica |
| Curva interrompida por grade | conservar máscara original; interpolar somente lacunas justificadas | interpolação não recupera detalhe perdido |
| Oscilações densas | examinar candidatos e continuidade por coluna | projeção mediana pode suavizar picos |
| Tempo ilegível | localizar marcas e validar múltiplas âncoras | não alegar exatidão superior ao pixel |
| RGB, tipos e bordas | explicitar contrato e conversão, float64 e âncora | zero padding muda resposta perto da borda |
| Áudio visualmente reconstruído | normalização documentada, comparação temporal e escuta | sem áudio original não há erro de áudio verdadeiro mensurável |
| Prazo próximo | priorizar requisitos e simplicidade | etapas futuras continuam exigindo autorização |

Validação detalhada: [validation_plan.md](validation_plan.md).
Sequência de desenvolvimento: [implementation_plan.md](implementation_plan.md).
