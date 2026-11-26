# Instruções permanentes do projeto

## Contexto e escopo

Trabalho de Processamento Digital de Imagens, UFPB 2026.2, professor Leonardo,
entrega prevista em 30/11/2026. Reconstruir aproximadamente os sinais Normal,
Still e VSD da Figure1.png e futuramente gerar normal.wav, still.wav e vsd.wav.
Manter código Python 3.11 simples, didático e explicável por toda a equipe.

Antes de qualquer etapa, ler este arquivo, a especificação oficial local em
docs/references/, docs/requirements.md e todos os relatórios anteriores.
A especificação oficial prevalece; distinguir exigências do professor,
restrições do usuário e decisões propostas. Documentar divergências.
Somente a Etapa 1 está autorizada. Não implementar algoritmos nem iniciar
etapas posteriores sem autorização explícita do usuário.

## Requisitos e limites

- Implementar futuramente correlação 2D não normalizada do zero, no domínio
  espacial, sem inverter a máscara, com zero padding e saída do tamanho da imagem.
  Aceitar máscara arbitrária e documentar ancoragem de dimensões pares.
- Não substituir essa função por cv2.filter2D, scipy.signal.correlate2d,
  convolução pronta ou equivalentes; filtros espaciais deverão usar a função do grupo.
- Automatizar segmentação dos três gráficos, remoção de grades, eixos, escalas,
  textos e anotações, preservando as curvas. Recortes manuais não são solução final.
- Planejar Gaussiano e Sobel, extração de pixels, inversão do eixo vertical,
  calibração temporal, duração, interpolação e reamostragem.
- Exportar futuramente WAV mono, PCM de 16 bits, 5.000 Hz; explicar limites
  da imagem e não prometer recuperação perfeita do áudio original.
- Não usar deep learning ou IA para extrair curvas ou substituir técnicas exigidas.
- Nunca fabricar dados, resultados, testes, referências, páginas ou histórico Git.

## Organização e práticas

src/ contém módulos por responsabilidade; main.py será o ponto de entrada.
Na Etapa 1, módulos e main.py contêm somente docstrings, sem funções fictícias.
data/raw/ e data/test_images/ guardam imagens locais; docs/references/ guarda
originais restritos. outputs/ contém somente resultados futuros e ignorados.
Versionar .gitkeep para diretórios vazios. Preservar originais sem modificação.
Usar NumPy, OpenCV, Matplotlib, Pillow e Pytest somente quando necessários;
wave pertence à biblioteca padrão. Justificar versões e uso em documentação.
Usar nomes claros, funções pequenas, docstrings, precisão numérica explícita
e comentários que expliquem decisões matemáticas e técnicas.
Não adicionar arquitetura, serviços ou dependências sem necessidade.

## Testes e documentação

Planejar testes em docs/validation_plan.md; diferenciar planejados de executados.
Verificar correlação com oráculos manuais, bordas, máscaras pares, negativos,
precisão e dimensões; futuramente validar ROIs, curvas, tempo e cabeçalhos WAV.
Executar verificações pertinentes antes dos commits. Não declarar aprovação
sem execução. Registrar comandos, versões, resultados e limitações reais.
Documentar decisões, fórmulas, parâmetros e conhecimentos para apresentação.

Cada etapa exige relatório independente, aprofundado e atualizado progressivamente:

1. docs/development_reports/01_project_setup.md
2. docs/development_reports/02_correlation.md
3. docs/development_reports/03_correlation_tests.md
4. docs/development_reports/04_segmentation.md
5. docs/development_reports/05_graphical_elements_removal.md
6. docs/development_reports/06_spatial_filtering.md
7. docs/development_reports/07_signal_extraction.md
8. docs/development_reports/08_audio_reconstruction.md
9. docs/development_reports/09_integrated_validation.md
10. docs/development_reports/10_final_report.md

Incluir identificação, materiais/fontes, requisitos, teoria, procedimentos,
arquivos, decisões, problemas reais, validação, histórico Git, limitações e
perguntas para defesa. Quando aplicável: pseudocódigo, exemplos manuais,
métricas, comparações e imagens autorizadas. Nunca preencher com resultados fictícios.
O relatório final acadêmico deverá ser PDF para envio e impressão, com introdução,
contextualização, teoria, objetivos, materiais e métodos, resultados, discussão,
conclusão, referências, intermediários, comparação de ondas e análise auditiva.

## Git e GitHub: obrigatório em todas as sessões

Usar o repositório existente viniciusrodriguesai/cardiac-signal-reconstruction.
Verificar status, remotos, branch, upstream e histórico antes de escrever.
Analisar alterações existentes e nunca sobrescrever trabalho alheio.
Fazer um commit por alteração pequena e independente, inclusive arquivo novo,
dependência, import, função, parâmetro, comentário, pontuação, teste e documentação.
Não acumular mudanças independentes, criar mudanças artificiais, commits vazios
ou separar mudanças inseparáveis de modo a quebrar o projeto.

Após CADA alteração independente, executar efetivamente:

```text
git status --short
git diff
# Para arquivos novos, ler também o conteúdo completo.
git add caminho/especifico
git diff --cached
git commit -m "tipo: specific English description"
git push
git status
```

Usar Conventional Commits em inglês e mensagens específicas. Se não houver
upstream: git push -u origin HEAD. Nunca usar git add . indiscriminadamente;
usar staging seletivo se necessário. Fazer push imediatamente quando possível.
Não ignorar falhas; preservar commits locais e registrar comandos de sincronização
caso o ambiente impeça push. Analisar divergências antes de qualquer integração.
Registrar hashes reais, arquivos, justificativas, verificações e resultados de push.
O relatório registra os commits anteriores; informar seu próprio hash final no
encerramento, sem ciclo de commits para autorreferência.

Nunca alterar visibilidade (deve permanecer privado), usar force push, reescrever
histórico, apagar branches sem autorização, inventar autoria/datas ou alterar
configuração global do Git sem autorização. Nunca versionar credenciais, tokens,
materiais do professor, arquivos compactados de origem, artigos de terceiros ou
intermediários sem autorização. Configurar e verificar .gitignore antes de baixar.
