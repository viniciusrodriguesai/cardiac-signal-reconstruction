# Requisitos e rastreabilidade

Levantamento inicial em 25/11/2026, atualizado em 27/11/2026 após a Etapa 8.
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

R01–R04 foram atendidos. A Etapa 3 executou 57 casos unitários e 14 ensaios
com os anexos em resolução integral, conforme o
[relatório da Etapa 3](development_reports/03_correlation_tests.md).
R05 foi atendido na Figure1.png oficial, com três regiões detectadas e
verificadas no [relatório da Etapa 4](development_reports/04_segmentation.md).
A Etapa 5 verificou R06–R07 nos três painéis e com camadas sintéticas
independentes. A Etapa 6 verificou R08 com Gaussiano e Sobel nos três
painéis oficiais e na suíte inicial de 149 testes. A Etapa 7 confirmou R09 e R10
nos três painéis oficiais. O reconhecimento clássico e a grade sustentaram 11
leituras por painel, duração de 0,500 s e 2.500 amostras float64 a 5.000 Hz.
O [relatório da Etapa 7](development_reports/07_signal_extraction.md) descreve
as ambiguidades, os resíduos e as estimativas de borda. A Etapa 8 conferiu
as malhas dos três NPZ, preservou seus conteúdos e verificou R11–R12 com a
releitura exata dos três WAVs. O [relatório da Etapa 8](development_reports/08_audio_reconstruction.md)
registra o ganho compartilhado, os cabeçalhos e o erro introduzido pela quantização.
Consulte os relatórios das [Etapas 5](development_reports/05_graphical_elements_removal.md)
e [6](development_reports/06_spatial_filtering.md).
O código comentado e os relatórios das funções contribuem para R13 e R14.
A comprovação desses dois requisitos para a entrega completa depende do pipeline.

| ID | Obrigação verificável | Origem exata | Evidência observada ou prevista |
|---|---|---|---|
| R01 | Correlação bidimensional genérica, não normalizada, imagem I e máscara h arbitrária | E p. 1, §2, Requisito 1 | Atendido. Oráculos manuais de máscaras variadas, tipos, sinais e linearidade na suíte da Etapa 3. |
| R02 | Implementação do zero, espacial, sem `scipy.signal.correlate2d`, `cv2.filter2D` ou substituto equivalente | E p. 1, Requisito 1 | Atendido. Quatro laços de multiplicação e soma em `src/correlation.py`, usados em todos os ensaios. |
| R03 | Zero padding com preservação das dimensões originais | E p. 1, Requisito 1 | Atendido. Forma, âncora par, centro, bordas e cantos verificados na suíte e nos anexos. |
| R04 | Testar a correlação nas imagens anexas | E p. 1, final do Requisito 1 | Atendido. Sete máscaras em `Shapes.png` e sete em `testpat.1k.color2.tif`, ambos íntegros e processados integralmente. |
| R05 | Isolar automaticamente Normal (a), Still (b) e VSD (c) | E p. 1, Requisito 2, item 1 | Atendido. Três ROIs RGB, sem sobreposição, na ordem oficial e com IoU 1,000 frente às referências independentes. |
| R06 | Eliminar automaticamente grade de fundo | E p. 1, Requisito 2, item 2 | Atendido para a Figure1.png. Grade ausente no quadro limpo, com cruzamentos preservados nos pontos verificados e com oráculo exato no sintético. |
| R07 | Remover eixos, marcas, textos, anotações e rótulos | E p. 1, Requisito 2, item 2 | Atendido para a Figure1.png. As anotações, os eixos e as escalas foram removidos do produto limpo. O ensaio sintético de texto unido à curva mostrou resíduo sinalizado. |
| R08 | Reduzir ruído/detectar bordas ou estrutura usando a correlação do grupo e máscaras apropriadas | E p. 1, Requisito 2, item 3 | Atendido na Figure1.png. Quatro Gaussianas, Sobel direto e Sobel após suavização executados em cada painel via `correlate2d`. As máscaras originais foram preservadas e os efeitos documentados. |
| R09 | Ler o eixo temporal e mapear a duração em segundos | E p. 1, Requisito 2, item 4 | Atendido na Figure1.png. OCR por modelos de fonte e associação com a grade validaram 33 rótulos e três durações de 0,500 s. O resíduo máximo foi inferior a 0,687 ms em todos os painéis. |
| R10 | Converter pixels da curva para tempo e reamostrar/interpolar | E p. 1, Requisito 2, item 4 | Atendido na Figure1.png. Três séries float64 finitas, com 2.500 amostras em [0; 0,500) a 5.000 Hz, preservam as amplitudes relativas do raster. As estimativas constantes nas bordas têm máscara própria. |
| R11 | Áudio a 5.000 amostras/s, PCM de 16 bits, mono | E p. 1, Requisito 2, item 4 | Atendido nos três WAVs. Cabeçalhos RIFF/PCM (código 1), releitura com wave e verificação independente dos bytes confirmam 2.500 frames, 0,500 s e igualdade integral com os códigos. |
| R12 | Salvar automaticamente normal.wav, still.wav e vsd.wav | E p. 1, Requisito 2, item 5 | Atendido. `main.py` gera três arquivos distintos em `outputs/audio/` diretamente dos NPZ calibrados. |
| R13 | Entregar scripts comentados e organizados | E p. 2, §3, item 1 | Scripts versionados até a exportação, com responsabilidades por módulo. Entrega acadêmica pendente. |
| R14 | Relatório detalha algoritmos e máscaras | E p. 2, §3, item 2 | Parcial. Correlação detalhada no [relatório da Etapa 2](development_reports/02_correlation.md), filtros no [relatório da Etapa 6](development_reports/06_spatial_filtering.md) e conversão PCM no [relatório da Etapa 8](development_reports/08_audio_reconstruction.md). Consolidação acadêmica pendente. |
| R15 | Relatório apresenta original e intermediários: grade, texto/eixos e sinal limpo | E p. 2, §3, item 2 | Parcial. A Etapa 5 produziu ROIs, máscaras, sobreposições e comparativo. A Etapa 6 acrescentou respostas brutas, prévias alinhadas e metadados locais. A inclusão na entrega acadêmica permanece pendente. |
| R16 | Comparar três áudios pela forma de onda e resposta audível | E p. 2, §3, item 2 | Parcial. Formas de onda e erros comparados na Etapa 8. Escuta e comparação integrada pendentes. |
| R17 | Entregar os três WAVs gerados | E p. 2, §3, item 3 | Parcial. Três WAVs gerados e verificados localmente. Entrega ao professor pendente. |
| R18 | Grupo de até cinco; envio dos nomes até 16/11/2026, assunto Equipe de PDI | E p. 2, Observação 1 | confirmação administrativa pela equipe; não enviada nesta sessão |
| R19 | Apresentação na data/horário da equipe e relatório impresso | E p. 2, Observação 2 | confirmação de agenda e exemplar para impressão |
| R20 | PDF e código enviados até início da primeira aula de apresentações | E p. 2, Observação 2 | entrega no canal definido pelo professor |
| R21 | Relatório contém introdução com teoria/objetivos, materiais e métodos, resultados, discussão e conclusão | E p. 2, Observação 2 | relatório acadêmico final |
| R22 | Todos conhecem o trabalho dos demais e comparecem à apresentação | E p. 2, Observação 3 | preparação coletiva e presença |
| R23 | Prazo de entrega de 30/11/2026 | E p. 1, cabeçalho | planejamento; horário de apresentação ainda a confirmar |

## Restrições adicionais do projeto e decisões propostas

Não atribuir os itens desta seção a frases inexistentes na especificação.

| ID | Regra/decisão | Proveniência |
|---|---|---|
| U01 | Não inverter a máscara; documentar centralização para dimensões pares | U; distinção apoiada por S pp. 285–289 |
| U02 | Sem deep learning ou modelos de IA para extrair as curvas | U |
| U03 | Sem recortes manuais na solução final; não fabricar experimentos | U, coerente com automação de E |
| U04 | Python 3.11, módulos simples, testes e documentação em português | U |
| U05 | A autorização atual cobre a Etapa 8, da validação dos NPZ à quantização, escrita e releitura dos WAVs. A Etapa 9 exige autorização própria. | U |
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
