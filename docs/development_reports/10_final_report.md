# Etapa 10 — Relatório acadêmico e preparação da entrega

## 1. Identificação e escopo

Trabalho de Introdução ao Processamento Digital de Imagens, Centro de Informática, Universidade Federal da Paraíba, período 2026.2. A especificação registra o prazo de 30/11/2026 e exige PDF e código até o início da primeira aula de apresentações. A apresentação com presença de toda a equipe e a entrega de relatório impresso ocorrem no horário definido para o grupo.

A Etapa 10 consolidou o método e as evidências experimentais em documentos acadêmicos e preparou o código e os WAVs para entrega local. O ponto de partida foi `272d1dd412237e85d3eb3e9d0c524a2a14621ae6`, com 178 commits em `main`, árvore limpa e upstream `origin/main`. A consulta autenticada ao GitHub retornou visibilidade PRIVATE. A comparação com o ponto de partida verificou que `src/`, `main.py`, `tests/`, `requirements.txt` e `pytest.ini` conservam o código validado na Etapa 9.

## 2. Materiais e fontes

O enunciado local foi lido nas duas páginas, com conferência visual. O artigo de Božo Tomas, Darko Zelenika, Željko Rončević e Antonija Krtalić foi consultado nas quatro páginas, com Figura 1 na p. 35. O artigo foi publicado nos anais da terceira conferência CONTENT em 2011, pp. 34–37 e ISBN 978-1-61208-157-1. O PDF e o [registro editorial](https://www.thinkmind.org/library/CONTENT/CONTENT_2011/content_2011_2_30_60024.html) não informam DOI do artigo. O DOI visível na bibliografia do PDF pertence à referência [8] do artigo.

Os slides identificam Leonardo Vidal Batista. Foram priorizadas as páginas físicas de amostragem e quantização (124–127), estrutura e correlação espacial (191–199), Gaussiano (201–205), Sobel (223–230), correlação não normalizada e convolução (273–294) e as passagens de amostragem e aliasing (405–427). O curso foi confirmado como Ciência de Dados e Inteligência Artificial (CDIA), UFPB. Vinícius Mangueira Trajano Rodrigues informou seu nome completo; a composição integral da equipe e o registro de inscrição não foram confirmados. Para as operações computacionais, a bibliografia inclui NumPy, Pillow e `wave` do Python.

Os nove relatórios de desenvolvimento foram usados como fontes internas de rastreabilidade, juntamente com `AGENTS.md`, `README.md`, a matriz, o plano de implementação, o plano de validação e o código definitivo. A revisão usou `metadata.json`, `audio_metrics.json`, o manifesto da Etapa 9, o inventário inicial e os intermediários reais de correlação, limpeza, filtragem, tempo, trajetória e PCM.

## 3. Relatório acadêmico e revisão

O relatório acadêmico local em `outputs/final_report/` contém capa, resumo com palavras-chave, sumário, introdução, materiais e métodos, resultados, discussão, conclusão e referências. A capa final traz o brasão oficial da UFPB, os dados acadêmicos confirmados e somente o nome autorizado para a capa. O relatório tem **25 páginas A4**, 14 figuras, 11 tabelas, 14 equações numeradas e seis referências bibliográficas. O corpo em Times New Roman 12, alinhamento justificado, 1,5 entre linhas, margens de 3 cm à esquerda e acima e 2 cm à direita e abaixo segue convenções acadêmicas adotadas pela equipe. A especificação exige estrutura e evidências, sem indicar ABNT obrigatória.

| Elementos | Seleção e motivo |
|---|---|
| Figuras 1–4 | Diagrama do fluxo, comparação de máscaras nos dois anexos, PNG oficial e regiões detectadas. |
| Figuras 5–9 | As três limpezas, exemplos de Gaussiano e Sobel, efeito da filtragem forte no VSD e réguas com os 33 rótulos reconhecidos. |
| Figuras 10–14 | Sobreposição da trajetória, comparações de ondas e de quantização, blocos temporais de energia e a figura integrada. |
| Tabelas 1–6 | Ferramentas, máscaras, oráculos da correlação, caixas e pixels classificados. |
| Tabelas 7–11 | Leitura temporal, colunas observadas e estimadas, PCM, erro, distribuição espectral e validação repetida. |
| Equações 1–14 | Correlação, Gaussiana e normalização, Sobel, pontuações de célula e palavra do OCR, ajuste temporal e resíduo, custo dinâmico, amplitude, interpolação, malha, ganho e PCM. |

Python 3.11 e python-docx 1.2.0 em um diretório temporário compuseram a versão editável. Matplotlib, NumPy e Pillow organizaram as imagens e gráficos a partir dos dados existentes. A prova inicial usou o Microsoft Word via COM. Os PDFs entregues foram impressos localmente no Chromium, a partir do mesmo conteúdo e das mesmas imagens do DOCX. A revisão abriu as 25 páginas do relatório e as cinco do guia em mosaicos renderizados pelo Poppler, com ampliação das equações, da régua e da tabela de PCM. PyMuPDF conferiu dimensões A4, ordem e texto extraível. O pacote reproduzível de texto, scripts e figuras fica local, ao lado do DOCX. O processamento de áudio conserva as dependências fixadas no projeto.

A primeira prova do Word apresentou páginas de continuação curtas, uma página apenas com rodapé e divergência no sumário. A composição mudou para quebras antes do parágrafo seguinte, foram encurtados trechos que estouravam a página e ajustadas alturas de figuras. O guia recebeu espaçamento próprio, mantendo distinção visual entre perguntas e respostas. A chamada ExportAsFixedFormat demorou e deixou o DOCX bloqueado em uma instância desta tarefa. Obteve-se uma prova inicial com SaveAs2. A exportação final pelo Chromium preservou a montagem A4 de 25 páginas e o sumário correspondente. O DOCX permanece editável e pode repaginar no Word. A leitura do inventário histórico também precisou aceitar o BOM e o nome de campo `file`. Nenhum desses ajustes alterou o programa de reconstrução.

A revisão final conferiu capa, sumário, margens A4, cabeçalhos e rodapés, números, texto, equações, figuras, legendas, tabelas e referências. O relatório usa os gráficos detalhados para ler máscaras, trajetórias e energia. A visão geral com cinco colunas permanece como síntese. O trabalho diferencia erro de aderência ao raster, erro da codificação PCM e fidelidade acústica. A avaliação impressa em papel depende da equipe.

## 4. Verificações executadas

| Comando ou verificação | Resultado |
|---|---|
| `.\.venv\Scripts\python.exe -m pytest -v` | 242 aprovados em 341,53 s. Sem falhas ou skips. |
| `.\.venv\Scripts\python.exe -m pytest -q` | 242 aprovados em 270,87 s. Sem falhas ou skips. |
| `.\.venv\Scripts\python.exe -m compileall -q src tests main.py` | Código de saída 0. |
| `.\.venv\Scripts\python.exe -m pip check` | Código de saída 0. Sem requisitos quebrados. |
| Inventário inicial | Sete originais e anexos conferidos por tamanho e SHA-256. Os três rasters também passaram por decodificação de integridade. |
| Manifesto da referência | 274 arquivos históricos conferidos por SHA-256. |
| Comparação dos WAVs | Três cabeçalhos conferidos byte a byte, 2.500 frames por arquivo e 7.500 códigos iguais aos arrays PCM. Iguais às duas execuções limpas e à referência histórica. |
| ZIP local | 39 entradas extraídas e comparadas por hash, incluindo 34 arquivos de código e suporte. Compilação da cópia extraída concluída. SHA-256 `10f2686f1d14bd4c0f0f2b0c4c8232d9821774ec3623442da6b025bce2cfc14c`. |
| Controle de versão | O índice contém apenas marcadores `.gitkeep` nos diretórios de originais, referências e saídas. |

Cada WAV contém PCM mono de 16 bits a 5.000 Hz, 0,500 s e 5.044 bytes. Foram registradas zero saturações e zero amostras nos limites de 16 bits. Os SHA-256 são `75358c64129564d75e6d7635cb34a44ec6d254a02a7c7a50e8b9fc3701503374` para Normal, `9d39ca5f398522ecdaf18c07b8e3e7112bab684b8a4be823a1ade87f2ed6f8d2` para Still e `ae8e8b62d187f3903584c8b5f86a7cbe7a482fe164eb94adbc2ce4630b3535ca` para VSD.

A Etapa 9 mediu duas execuções limpas de 100,076 s e 102,128 s no pipeline e registrou resultados idênticos. No clone sem materiais foram 228 aprovações e 14 skips. No clone com originais, 241 aprovações e um skip, relativo à ausência de intermediários históricos. Arial e Liberation Sans foram verificadas em Windows. Aileron apresentou falha no Normal e leitura incompleta no Still. As duas execuções atuais da suíte usaram o ambiente principal, com os artefatos necessários; o conjunto de experimentos históricos foi preservado.

## 5. Entregáveis e requisitos

`outputs/final_report/` reúne `Relatorio_Tecnico_PDI.pdf`, `Relatorio_Tecnico_PDI.docx`, as figuras, instruções de reprodução, `Guia_de_Defesa_PDI.pdf` (5 páginas e 48 perguntas), `Roteiro_Apresentacao.md` (6, 10 ou 15 minutos) e `Avaliacao_Auditiva.md`. O ensaio da apresentação pode rodar `main.py` em paralelo enquanto a equipe mostra saídas anteriores identificadas como tais. O registro da escuta informado pelo avaliador foi incorporado ao PDF, ao DOCX e ao arquivo Markdown local em 30/11/2026, conforme a seção 5.1.

`outputs/entrega_final/` reúne o PDF final, código-fonte, instruções e os três WAVs individuais. O ZIP opcional tem o mesmo conteúdo. A entrada original distribui-se pelo canal do professor e deve ser posicionada em `codigo_fonte/data/raw/Figure1.png`. Os anexos de correlação também permanecem locais e têm caminhos indicados nas instruções. A entrega foi preparada localmente e depende de submissão pela equipe. Os materiais oficiais, seus derivados e os resultados ficam fora do Git.

A [matriz](../requirements.md) registra o estado de cada requisito. R01–R12 têm validação técnica no escopo oficial. R13 e R17 têm entregáveis preparados; R14, R15 e R21 têm evidência no relatório final local. R16 reúne a comparação de ondas, espectro e energia e a escuta humana registrada na seção 5.1, incorporada ao relatório acadêmico local. R18 depende do registro de inscrição da equipe. R19, R20 e R22 envolvem a apresentação, a impressão, o envio e o comparecimento da equipe. R23 registra o prazo oficial e aguarda comprovação de cumprimento.

### 5.1 Registro da avaliação auditiva humana — 30/11/2026

**Avaliador:** Vinícius Mangueira Trajano Rodrigues — Ciência de Dados e Inteligência Artificial (CDIA), Centro de Informática, Universidade Federal da Paraíba (UFPB).

| Critério | Resposta do avaliador |
|---|---|
| Reprodução normal dos três áudios | Sim |
| Percepção das batidas cardíacas | Sim |
| Diferenças sonoras entre os três sinais | Parcialmente |
| Ruídos ou distorções indesejadas percebidos | Não |
| Sinal de maior intensidade aparente | Não foi possível distinguir |
| Observação livre | Poucas observações adicionais |

**Texto para inclusão na seção de resultados e discussão do relatório acadêmico:**

A avaliação auditiva qualitativa foi relatada por Vinícius Mangueira Trajano Rodrigues após escutar os arquivos normal.wav, still.wav e vsd.wav. Os três arquivos tocaram normalmente, com percepção dos batimentos cardíacos. O avaliador não identificou ruídos ou distorções indesejadas. As diferenças sonoras entre os sinais foram percebidas parcialmente; ele não conseguiu distinguir qual apresentava maior intensidade e teve poucas observações adicionais.

A observação demonstra que os sinais reconstruídos foram audíveis para o avaliador, mas indica limitações na diferenciação perceptiva entre as três condições. Trata-se de uma avaliação subjetiva de um único avaliador; não foi informado o equipamento de reprodução, o nível de volume ou a realização de escuta cega. Não se estabelece fidelidade à gravação original, ausência objetiva de distorção nem validade clínica ou diagnóstica.

**Dados confirmados para a capa:** Universidade Federal da Paraíba; Centro de Informática; Curso de Ciência de Dados e Inteligência Artificial; Vinícius Mangueira Trajano Rodrigues; Introdução ao Processamento Digital de Imagens; professor Leonardo Vidal Batista; período 2026.2; João Pessoa – PB; 2026. O usuário confirmou somente Vinícius para a capa.

Este registro foi incorporado à documentação versionada e aos arquivos acadêmicos locais. A data e hora exatas da escuta, o dispositivo e o ambiente não foram informados; o registro local indica essas lacunas sem supor detalhes.

## 6. Histórico do Git

| Commit | Arquivo | Motivo e resultado |
|---|---|---|
| `272d1dd412237e85d3eb3e9d0c524a2a14621ae6` | Matriz anterior | Base de trabalho em `main`, igual a `origin/main` no início. |
| `e971736b89965ba30b7a6919488e7fc23f7418e4` | `docs/requirements.md` | Atualização de rastreabilidade. Diff, staging seletivo e push confirmado em origin/main. |
| `f0b346c` | `docs/requirements.md` | Escuta humana e estado do relatório final registrados; commit local integrado ao remoto por `4d9e5d1`. |
| `b9deb39` | Este relatório | Dados acadêmicos e escuta registrados em atualização recebida de `origin/main` e preservada na integração. |

O hash do presente relatório é informado no encerramento, a partir da revisão final do Git.

## 7. Encerramento acadêmico e defesa

O nome de Vinícius Mangueira Trajano Rodrigues, o curso e a escuta humana foram registrados. O PDF, o DOCX e o pacote local foram atualizados, e a indicação de versão preliminar foi retirada. Confirmar a situação da inscrição prevista para 16/11/2026, data e duração da apresentação, horário da primeira aula e canal de submissão; imprimir em A4, concluir a submissão e comparecer à apresentação.

Para a defesa, cada pessoa deve ser capaz de calcular a correlação na borda, explicar a dependência da fonte do OCR, derivar 2.500 frames com último instante em 0,4998 s e justificar a diferença entre distância ao raster, erro de PCM e fidelidade frente à gravação original.

## 8. Atualização local do documento final

Em 30/11/2026, `outputs/final_report/reproducao/relatorio.txt`, `gerar_docx.py` e `gerar_html.py` foram atualizados para manter capa, escuta e rodapés nas próximas gerações. A capa usa uma imagem do brasão hospedada pela [UFPB](https://www.ce.ufpb.br/ufpb/image-base/brasao-ufpb-2025.png/view), centralizada e dimensionada apenas pela largura. A fonte formal do documento é Times New Roman. O registro da escuta também foi salvo em `outputs/final_report/Avaliacao_Auditiva.md`. Esses arquivos e os entregáveis permanecem ignorados pelo Git conforme a política de materiais e saídas do projeto.

O DOCX foi gerado com a cópia Python do runtime de documentos e `gerar_docx.py`; o PDF foi impresso localmente pelo Chromium com `gerar_html.py`. O Microsoft Word exportou o DOCX para PDF de revisão. A primeira exportação do DOCX desta atualização tinha 28 páginas por continuações curtas nas seções 2.1, 3.8 e referências. A redução de espaço em tabelas, o espaçamento simples das referências e a redação mais concisa da avaliação eliminaram essas continuações. A exportação final do Word e o PDF de entrega têm 25 páginas A4 cada. O sumário indica a avaliação na página 22 e a conclusão na página 25, em ambos.

O Poppler renderizou as 25 páginas de cada formato para inspeção visual. A capa, o resumo, o sumário, a avaliação na página 22 e a conclusão foram ampliados e conferidos. Não foram observados cortes, sobreposições nem a marca de versão preliminar. A contagem da fonte permaneceu em 14 figuras, 11 tabelas e 14 equações. `empacotar.py` atualizou a cópia do PDF e o ZIP em `outputs/entrega_final/`, extraiu e verificou 39 entradas, incluindo 34 arquivos de código e suporte. O SHA-256 do ZIP atualizado é `9697d30c2e2478b8833b08241bbd33c8c6ec70834e682d5c54cb50e5d398a254`. Não houve alteração no programa de reconstrução nem nova execução da suíte de 242 testes nesta revisão documental.
