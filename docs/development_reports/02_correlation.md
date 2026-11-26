# Relatório 02 — Correlação bidimensional não normalizada

## 1. Identificação e escopo

| Campo | Registro |
|---|---|
| Projeto | cardiac-signal-reconstruction |
| Instituição e disciplina | Universidade Federal da Paraíba, Introdução ao Processamento Digital de Imagens |
| Período e professor | 2026.2, professor Leonardo |
| Etapa e data | 2 — Implementação da correlação bidimensional, 26/11/2026 (UTC−03) |
| Prazo oficial do trabalho | 30/11/2026 |
| Ambiente utilizado | Windows, PowerShell, Python 3.11.0 da `.venv` e NumPy 2.2.6 |
| Estado funcional | Função implementada e conferida com matrizes pequenas. Suíte formal e ensaios com os anexos previstos para a Etapa 3. |

O objetivo é implementar o operador espacial que servirá de base aos filtros
do grupo. A especificação exige uma correlação 2D genérica, sem normalização,
desenvolvida do zero e com extensão por zeros para preservar o tamanho da
imagem. Isso corresponde a R01–R03 na [matriz de requisitos](../requirements.md).
A especificação também exige testar os anexos (R04). O usuário autorizou a
implementação e as verificações preliminares nesta etapa e reservou os anexos
e a suíte para a Etapa 3. Os demais componentes do trabalho serão desenvolvidos
nas fases correspondentes do [plano](../implementation_plan.md).

## 2. Fontes consultadas e relação com o método

A paginação é física, com a primeira página numerada como 1. A especificação
(pp. 1–2) e os intervalos de slides abaixo foram lidos por extração de texto
e conferidos visualmente em páginas renderizadas com Poppler.

| Material e páginas | Conteúdo aplicado ou consultado |
|---|---|
| Especificação oficial, p. 1, §2, Requisito 1 | Máscara arbitrária, soma não normalizada no espaço, zero padding, saída do tamanho da imagem e futuros ensaios com os anexos. |
| Especificação oficial, p. 1, Requisito 2, item 3, e p. 2, §3 | Os filtros espaciais do pipeline usarão a correlação própria. A entrega exige código organizado e documentação dos algoritmos e máscaras. |
| Slides, pp. 191–194 | Operações locais, extensão por zeros em bordas e produto interno de Frobenius da máscara com a vizinhança. O box tem pesos `1/9` definidos na máscara. |
| Slides, pp. 195–199 | Esquemas da passagem de pixel fonte para destino, efeito do tamanho da máscara de média e exercício com e sem extensão por zeros. |
| Slides, pp. 273–281 | Correlação não normalizada em 1D e deslocamentos sucessivos com produto interno em cada posição. Os exercícios sem extensão ilustram por que é preciso definir a borda. |
| Slides, pp. 282–284 | Linearidade com máscara fixa e exemplo com coeficientes de sinais opostos. |
| Slides, pp. 285–291 | Convolução em 1D/2D, rebatimento da máscara nas duas direções e posição do pivô, inclusive no desenho `4×4` da p. 289. |
| Slides, pp. 292–294 | Exemplos de máscaras, somas usuais para integração/diferenciação e comparação das fórmulas de correlação e convolução. |

A exigência da especificação prevalece sobre os exercícios que omitem a extensão.
O uso de quatro laços explícitos, NumPy como apoio, contrato 2D e proteção de
precisão vêm da autorização da Etapa 2. A âncora para dimensões pares e o
`float64` concretizam as propostas D01 e D02 da Etapa 1. O desenho da p. 289
mostra uma âncora particular na comparação de operações. Nesta função,
a escolha fixa de índice por eixo explicita a convenção do projeto.

Os PDFs consultados são os originais locais `Especificacao_do_Trabalho_Pratico.pdf`
e `PDI2026.2.pdf` em `docs/references/`. O [relatório da Etapa 1](01_project_setup.md)
registra sua procedência e inventário. As referências ficam no armazenamento
local conforme o `.gitignore`.

## 3. Fundamentação matemática

### 3.1. Produto interno de máscara e vizinhança

Sejam a imagem real $I$ com $H$ linhas e $W$ colunas, a máscara real
$h$ com $m$ linhas e $n$ colunas, e a âncora $(a,b)$ da máscara.
Para índices iniciados em zero, estende-se a imagem por

$$
I_0[r,c]=
\begin{cases}
I[r,c], & 0\le r<H,\ \ 0\le c<W,\\
0, & \text{caso contrário}.
\end{cases}
$$

A saída $g$ é dada por

$$
g[i,j] = \sum_{u=0}^{m-1}\sum_{v=0}^{n-1}
h[u,v]\,I_0[i+u-a,\ j+v-b],
\qquad 0\le i<H,\ \ 0\le j<W.
$$

$i,j$ localizam o pixel de saída. $u,v$ localizam o coeficiente percorrido
dentro de $h$. $u-a,v-b$ são os deslocamentos do pixel de entrada em relação
à posição de saída. Quando $u=a$ e $v=b$, a máscara está lendo $I[i,j]$.
A soma de produtos elemento a elemento é o produto interno de Frobenius de
duas matrizes reais de mesmo tamanho, aqui a vizinhança e a máscara. A definição
é não normalizada porque o resultado é a própria soma dos produtos. Uma
máscara de média pode trazer pesos já divididos por $mn$. Esses pesos são
responsabilidade de quem fornece a máscara e a função os aplica como recebidos.

### 3.2. Âncora, extensão e dimensões

Adota-se $a=\lfloor m/2\rfloor$ e $b=\lfloor n/2\rfloor$. Uma dimensão
ímpar tem uma posição central. Para dimensão par $2k$, os dois índices
centrais são $k-1$ e $k$, e a convenção escolhe $k$, o segundo. Isso
determina o preenchimento em cada lado.

| Máscara | Âncora | Acima / abaixo | Esquerda / direita |
|---|---|---|---|
| `1×1` | `(0,0)` | `0 / 0` | `0 / 0` |
| `3×3` | `(1,1)` | `1 / 1` | `1 / 1` |
| `2×2` | `(1,1)` | `1 / 0` | `1 / 0` |
| `2×3` | `(1,1)` | `1 / 0` | `1 / 1` |

Em geral, o preenchimento é $a,m-1-a$ na vertical e $b,n-1-b$ na
horizontal. A matriz estendida $P$ tem dimensões
$(H+m-1)\times(W+n-1)$. O pixel $I[i,j]$ fica em $P[i+a,j+b]$.
Assim, $I_0[i+u-a,j+v-b]$ é lido diretamente como $P[i+u,j+v]$.
O menor índice de linha consultado é $0$ e o maior é
$(H-1)+(m-1)=H+m-2$, exatamente a última linha de $P$.
O mesmo raciocínio vale para a coluna. Isso cobre todas as janelas, até se a
máscara for maior que a imagem. Como os únicos destinos são os $H W$ pares
$(i,j)$ do domínio original, a saída tem exatamente $H\times W$. Os zeros
entram na soma com contribuição zero para quaisquer coeficientes finitos.
Uma borda pode responder de modo diferente do interior porque parte da
vizinhança se encontra fora da imagem.

### 3.3. Correlação e convolução

A correlação percorre `h[u,v]` na ordem original com os deslocamentos positivos
`u-a` e `v-b`. A convolução, escrita para a mesma origem da máscara, usa

$$
(I*h)[i,j] = \sum_{u=0}^{m-1}\sum_{v=0}^{n-1}
h[u,v]\,I_0[i+a-u,\ j+b-v].
$$

Ao escrever essa convolução como correlação, a mudança de variáveis
$u'=m-1-u,\ v'=n-1-v$ reflete os coeficientes nos dois eixos e leva a
âncora para $(m-1-a,n-1-b)$. Em uma máscara de lados ímpares, a âncora
central coincide com sua reflexão. Em um eixo par ela troca de posição central,
o que também afeta o alinhamento. Uma máscara simétrica ímpar pode esconder
uma inversão acidental. O exemplo assimétrico da seção 5 explicita a diferença.

### 3.4. Custo

Os dois laços externos visitam $H W$ posições. Para cada posição, os dois
internos executam $mn$ multiplicações e $mn$ adições, incluindo os pesos
que multiplicam zeros de borda. O tempo total é $\Theta(HWmn)$, incluindo
conversão, inspeção de finitude e preenchimento. O espaço adicional de pico
é da ordem de $(H+m-1)(W+n-1)+HW+mn$ elementos, incluindo imagem
estendida, saída e possíveis cópias/campos temporários da conversão e da
validação. A soma escalar e os índices ocupam espaço constante por posição.
A função lê uma vizinhança por índices e guarda somente o valor acumulado.

## 4. Implementação e decisões

O ponto de uso é `from src.correlation import correlate2d`. A função recebe
imagem e máscara como arrays ou sequências aninhadas compatíveis com
`np.asarray` e retorna um novo `numpy.ndarray` 2D de tipo `float64`.
O módulo tem duas responsabilidades locais.

1. `_matriz_real_2d` converte a entrada para um array regular, valida
   dimensão, cardinalidade e tipo, converte para `float64` e verifica se
   todos os valores convertidos são finitos. Aplica a mesma política à
   imagem e à máscara e identifica o argumento na mensagem.
2. `correlate2d` calcula a âncora inteira por eixo. Cria a matriz estendida
   com `np.zeros`, coloca a imagem na região iniciada em `(a,b)` e aloca a
   saída com `np.empty`. Cada posição recebe um valor antes do retorno.
3. Os índices dos laços externos identificam a coordenada de saída e o início
   da janela na matriz estendida. Os índices internos percorrem a máscara
   por linha e por coluna. Somam-se ao início da janela para ler o pixel
   correspondente. A multiplicação e a acumulação são explícitas, com
   acumulador reiniciado em zero para cada destino.
4. A matriz estendida e a saída são alocações próprias. A conversão pode
   compartilhar memória se a entrada já for `float64`, e essa visão é usada
   para leitura. Por isso a função aceita inclusive arrays somente leitura.

```text
I, h ← validar ambos como matrizes 2D e converter para float64
H, W ← dimensões de I
m, n ← dimensões de h
a, b ← m // 2, n // 2
P ← zeros de dimensões (H + m − 1) × (W + n − 1)
copiar I para P[a : a + H, b : b + W]
g ← matriz de saída com dimensões H × W

para i de 0 a H − 1
    para j de 0 a W − 1
        soma ← 0 em float64
        para u de 0 a m − 1
            para v de 0 a n − 1
                soma ← soma + P[i + u, j + v] × h[u, v]
        g[i, j] ← soma
retornar g
```

| Condição | Comportamento |
|---|---|
| Entrada que não forma array retangular | `ValueError` informa qual argumento deve formar uma matriz 2D retangular. |
| Escalar, vetor 1D ou imagem com dimensão de canais | `ValueError` exige exatamente duas dimensões. |
| Qualquer eixo com zero elementos | `ValueError` exige pelo menos uma linha e uma coluna. |
| Texto, complexo ou dtype de objetos | `TypeError` exige valores reais ou booleanos. Arrays booleanos correspondem a 0 e 1 após a conversão. |
| `NaN`, infinitos ou conversão que produz valor fora da faixa de `float64` | `ValueError` exige valores finitos na faixa adotada. |
| Produto ou soma intermediária fora da faixa de `float64` | `OverflowError` interrompe a chamada. A política local do NumPy detecta overflow e operação inválida e restaura a configuração ao sair. |

Converter antes de multiplicar evita a aritmética modular de inteiros de
imagem como `uint8`. A saída mantém casas decimais, valores negativos e valores
maiores que 255. `float64` ainda arredonda frações sem representação binária
exata e pode arredondar inteiros acima de $2^{53}$. Somas
sequenciais podem perder termos pequenos sob cancelamento forte. Valores
extremamente pequenos podem sofrer underflow e arredondar até zero.
Essa implementação prioriza a soma direta ensinada em aula. A avaliação de
estabilidade sob dados extremos pertence à validação posterior. Em caso de
overflow intermediário, a execução é interrompida mesmo quando um termo
posterior pudesse cancelar parte do valor.

A alocação explícita do padding deixa visíveis as quatro margens e evita uma
condição de borda a cada produto. Uma alternativa seria checar a validade de
cada índice no interior dos laços. `np.pad` também poderia preencher sem fazer a
correlação. A alocação seguida da cópia mostra diretamente a origem da
vizinhança. Os produtos e a soma ficaram nos quatro laços para reproduzir o
procedimento da aula. Para imagens coloridas, o chamador poderá converter
para cinza ou aplicar a função separadamente a cada plano 2D. A escolha
para os anexos será avaliada na Etapa 3.

## 5. Exemplos manuais e resultados observados

As matrizes esperadas abaixo foram calculadas pela soma dos produtos escritos
em cada caso. As saídas foram obtidas de `correlate2d` usando a `.venv`.
As coordenadas começam em zero.

### 5.1. Identidade, zeros e padding nas quatro bordas

Usa-se $I=[[1,2],[3,4]]$. Com $h=[[1]]$, $P=I$ e os quatro produtos
são $1\cdot1,\ 2\cdot1,\ 3\cdot1,\ 4\cdot1$. A saída esperada é
`[[1,2],[3,4]]` e a obtida foi `[[1.0,2.0],[3.0,4.0]]`.

Para a identidade `3×3`, $h=[[0,0,0],[0,1,0],[0,0,0]]$. A matriz com
padding é a mesma para a máscara `3×3` de uns da terceira verificação.

```text
P = [0 0 0 0
     0 1 2 0
     0 3 4 0
     0 0 0 0]
```

Na identidade `3×3`, os oito pesos fora do centro são zero em qualquer
posição. Os termos dos centros são $1\cdot1,2\cdot1,3\cdot1,4\cdot1$
e o código retornou `[[1.0,2.0],[3.0,4.0]]` como previsto.

Com $h=[[1,1,1],[1,1,1],[1,1,1]]$, a soma direta das janelas é

```text
g[0,0] = (0+0+0) + (0+1+2) + (0+3+4) = 10
g[0,1] = (0+0+0) + (1+2+0) + (3+4+0) = 10
g[1,0] = (0+1+2) + (0+3+4) + (0+0+0) = 10
g[1,1] = (1+2+0) + (3+4+0) + (0+0+0) = 10
```

Cada parcela foi multiplicada por 1. O resultado observado foi
`[[10.0,10.0],[10.0,10.0]]`, igual ao esperado e ainda `2×2`. É também
um exemplo em que a máscara é maior que a imagem e a soma conserva 10
sem dividir por 9.

Para $h=[[0,0],[0,0]]$, a âncora é `(1,1)` e a matriz estendida é
$P=[[0,0,0],[0,1,2],[0,3,4]]$. Cada janela tem quatro produtos com
peso zero. Por exemplo, em `(1,1)` a soma é
$1\cdot0+2\cdot0+3\cdot0+4\cdot0=0$. A saída esperada
`[[0,0],[0,0]]` coincide com `[[0.0,0.0],[0.0,0.0]]` retornada.

### 5.2. Máscara assimétrica par

Com a mesma $I$ e o mesmo $P$ do caso `2×2` anterior, use
$h=[[1,2],[3,4]]$, com âncora `(1,1)`. As quatro contas são

```text
g[0,0] = 0×1 + 0×2 + 0×3 + 1×4 = 4
g[0,1] = 0×1 + 0×2 + 1×3 + 2×4 = 11
g[1,0] = 0×1 + 1×2 + 0×3 + 3×4 = 14
g[1,1] = 1×1 + 2×2 + 3×3 + 4×4 = 30
```

A previsão `[[4,11],[14,30]]` coincide com a saída
`[[4.0,11.0],[14.0,30.0]]`. A mesma janela interna com os pesos
invertidos daria $1\cdot4+2\cdot3+3\cdot2+4\cdot1=20$.
Pela fórmula da convolução com a origem original `(1,1)`, essa janela
inteira ocorre em `(0,0)` após o ajuste de âncora descrito na seção 3.3.
O valor 20 é uma comparação manual de orientação. A função do projeto
executou somente a correlação.

### 5.3. Máscara retangular, valores negativos e frações

```text
I = [1.5  -2     0.5       h = [ 0.5  -1     2
     3     0.25 -1  ]           -2     0.25  1.5]

P = [0  0     0     0    0
     0  1.5  -2     0.5  0
     0  3     0.25 -1    0]
```

A âncora é `(1,1)`, com um zero acima e um de cada lado. As
duas parcelas entre parênteses correspondem às duas linhas da máscara.

```text
g[0,0] = (0×0.5 + 0×(-1) + 0×2) + (0×(-2) + 1.5×0.25 + (-2)×1.5)
       = 0 + (0 + 0.375 - 3) = -2.625
g[0,1] = (0×0.5 + 0×(-1) + 0×2) + (1.5×(-2) + (-2)×0.25 + 0.5×1.5)
       = 0 + (-3 - 0.5 + 0.75) = -2.75
g[0,2] = (0×0.5 + 0×(-1) + 0×2) + ((-2)×(-2) + 0.5×0.25 + 0×1.5)
       = 0 + (4 + 0.125 + 0) = 4.125
g[1,0] = (0×0.5 + 1.5×(-1) + (-2)×2) + (0×(-2) + 3×0.25 + 0.25×1.5)
       = (0 - 1.5 - 4) + (0 + 0.75 + 0.375) = -4.375
g[1,1] = (1.5×0.5 + (-2)×(-1) + 0.5×2) + (3×(-2) + 0.25×0.25 + (-1)×1.5)
       = (0.75 + 2 + 1) + (-6 + 0.0625 - 1.5) = -3.6875
g[1,2] = ((-2)×0.5 + 0.5×(-1) + 0×2) + (0.25×(-2) + (-1)×0.25 + 0×1.5)
       = (-1 - 0.5 + 0) + (-0.5 - 0.25 + 0) = -2.25
```

Resultado esperado e efetivamente obtido, com dimensão `2×3`:

```text
[[-2.625, -2.75,    4.125],
 [-4.375, -3.6875, -2.25 ]]
```

### 5.4. Casos numéricos de uma posição

Com máscara `1×1`, o padding tem largura zero e $P=I$. Para
$I=[[255]]$ e $h=[[255]]$, ambos `uint8`, a conta manual dá
$255\cdot255=65025$, e a saída foi `[[65025.0]]`. Para $I=[[0.1]]$
e $h=[[0.2]]$, o resultado em aritmética decimal exata é `[[0.02]]`.
O valor observado em `float64` foi `[[0.020000000000000004]]` e atendeu
às tolerâncias absoluta e relativa de `1e-12`, adotadas do plano para
esse caso bem condicionado. As outras sete matrizes foram comparadas por
igualdade exata.

## 6. Verificação preliminar efetivamente executada

A entrada do Python foi passada por um here-string PowerShell ao executável
já existente, `.\.venv\Scripts\python.exe -`. O conteúdo executado está no
Anexo A. As oito comparações de matriz passaram e confirmaram o `shape`
da imagem, saída `float64`, ausência de compartilhamento de memória com
as entradas e os dois arrays intactos após a chamada. Os arrays receberam
`write=False` para também conferir que o cálculo funciona sem acesso de escrita.

Listas 2D passadas diretamente produziram `[[6.0]]` para `[[2]]` e
`[[3]]`. O caso booleano `[[True]]` com `[[False]]` produziu
`[[0.0]]`. Onze verificações de rejeição confirmaram as classes e trechos
das mensagens abaixo.

| Entrada | Classe esperada e obtida | Mensagem observada |
|---|---|---|
| Imagem de forma `(0,2)` / máscara de forma `(2,0)` | `ValueError` nos dois casos | A imagem / A máscara deve ter pelo menos uma linha e uma coluna. |
| Imagem `[1,2]` / forma `(2,2,3)` | `ValueError` nos dois casos | A imagem deve ter exatamente duas dimensões. |
| Máscara `[[1,2],[3]]` | `ValueError` | A máscara deve formar uma matriz 2D retangular. |
| Imagem `[[NaN]]` / máscara `[[Inf]]` | `ValueError` nos dois casos | A imagem / A máscara deve conter valores finitos na faixa de float64. |
| Imagem com texto / máscara com número complexo | `TypeError` nos dois casos | A imagem / A máscara deve conter valores reais ou booleanos. |
| Produto de `1e308` por `2` / soma de dois produtos iguais a `1e308` | `OverflowError` nos dois casos | A correlação excedeu a faixa numérica de float64. |

Outros comandos executados no PowerShell:

- `.\.venv\Scripts\python.exe -c "import sys, numpy; print(sys.version); print(numpy.__version__)"`
  confirmou Python 3.11.0 e NumPy 2.2.6.
- `.\.venv\Scripts\python.exe -m pip check` retornou
  `No broken requirements found.`.
- `.\.venv\Scripts\python.exe -m compileall -q src/correlation.py` antes
  do commit e `.\.venv\Scripts\python.exe -m compileall -q src tests main.py`
  após o commit retornaram código 0. A importação de `correlate2d` seguida de
  nova chamada com a máscara assimétrica retornou a mesma matriz.
- `pdftotext -layout -enc UTF-8 docs/references/Especificacao_do_Trabalho_Pratico.pdf -`
  extraiu as duas páginas. O mesmo comando com `-f 191 -l 199` e
  `-f 273 -l 294` extraiu os intervalos dos slides de
  `docs/references/PDI2026.2.pdf`. `pdftoppm -f <primeira> -l <última> -scale-to 520 -png`
  renderizou esses intervalos e as duas páginas oficiais, agrupados em folhas
  de consulta locais com Pillow para inspeção.

A primeira leitura dos documentos Markdown apresentou caracteres acentuados
incorretos na saída do PowerShell. A leitura foi repetida em UTF-8. Poppler
emitiu avisos sobre as fontes `Symbol` e `ArialUnicode`. A revisão combinou
texto e páginas renderizadas para conferir os símbolos, a âncora e as
figuras relevantes. As verificações da função passaram na execução
preliminar. O tempo de execução em anexos grandes ainda precisa ser medido.

A Etapa 3 deverá transformar os oráculos manuais em casos parametrizados,
ampliar a cobertura de máscaras e formatos (inclusive `2×4`, `1×N` e
`N×1`), verificar linearidade e tolerâncias e testar `Shapes.png` e
`testpat.1k.color2.tif` após escolher o tratamento de cor. O plano desses
casos está em [validation_plan.md](../validation_plan.md). A sessão da Etapa 2
incluiu apenas as verificações preliminares descritas aqui, fora da suíte.

## 7. Git e rastreabilidade

Na abertura, `git status --short --branch`, `git remote -v`,
`git branch -vv`, `git log -12 --oneline --decorate` e
`git rev-parse HEAD origin/main` confirmaram a branch `main`, árvore limpa,
upstream `origin/main` e base `fa7e1c5fbd9f79297af0f072e5e6312e3592df36`.
`git ls-remote --heads origin main` retornou o mesmo hash.
`gh repo view --json nameWithOwner,visibility,defaultBranchRef` confirmou
`PRIVATE` e branch padrão `main`. A inspeção de `git ls-files docs/references data`
listou apenas os `.gitkeep` nessas pastas.

| Hash | Mensagem | Arquivo e justificativa | Resultado |
|---|---|---|---|
| `fd4e83c220a065ef85079dcc2f0ebf3adda3298c` | `feat: implement spatial two-dimensional correlation` | `src/correlation.py`. Introduz a função utilizável, seu contrato e a implementação espacial. | Verificações manuais e compilação com retorno 0. Push `fa7e1c5..fd4e83c main -> main` e árvore limpa. |
| `6457379f16d705f6b96741ed6fe1fe93afe246ec` | `docs: explain and verify the correlation implementation` | `docs/development_reports/02_correlation.md`. Registra teoria, implementação, oráculos, resultados e defesa. | Arquivo novo lido e revisado. Push `fd4e83c..6457379 main -> main` e árvore limpa. |
| `59974b8ad1bc220f80d24f391a94cde165688b7b` | `docs: show how to run the implemented correlation` | `README.md`. Atualiza estado e oferece um comando reproduzível para o operador. | Exemplo conferido no ambiente virtual. Push `6457379..59974b8 main -> main` e árvore limpa. |
| `54c77b660e34af43ffb4d27ea01ec3649913fec0` | `docs: record the correlation requirements implemented` | `docs/requirements.md`. Registra R01–R03, as decisões D01–D02 e a pendência R04. | Rastreabilidade e diff revisados. Push `59974b8..54c77b6 main -> main` e árvore limpa. |
| `b2a2da26ff1d8d4b85cba26fb20c251c79bb523a` | `docs: mark correlation implementation stage complete` | `docs/implementation_plan.md`. Registra a conclusão da Etapa 2 e as decisões restantes. | Estado e diff revisados. Push `54c77b6..b2a2da2 main -> main` e árvore limpa. |
| `527ee8b1971a20baa168110deeceb89070db136c` | `docs: record preliminary correlation validation coverage` | `docs/validation_plan.md`. Atualiza a cobertura com base nas execuções e mantém a referência da suíte formal. | Casos confrontados com a saída e o relatório. Push `b2a2da2..527ee8b main -> main` e árvore limpa. |
| `dade230762321e8aa6e788491ec1cf828eedd7aa` | `docs: identify correlation in the source package` | `src/__init__.py`. Atualiza a identificação do pacote para indicar onde a correlação está disponível. | Importação e chamada de uma posição retornaram código 0. Push `527ee8b..dade230 main -> main` e árvore limpa. |
| `c841cb419182b9d65ca567e6541d922c9a829a37` | `docs: clarify the reserved pipeline entry point` | `main.py`. Atualiza a docstring para explicar o ponto de entrada e o uso direto da correlação. | Execução do arquivo com retorno 0 e sem saída. Push `dade230..c841cb4 main -> main` e árvore limpa. |

Para cada alteração, executaram-se, na ordem, `git status --short`,
`git --no-pager diff`, `git diff --check`, staging seletivo com
`git add -- <arquivo>`, `git --no-pager diff --cached`,
`git diff --cached --check`, `git commit -m "<mensagem da tabela>"`,
`git push`, `git status` e `git log -1 --format='%H %s'`.
Antes do staging, conferiu-se o índice com `git diff --cached --name-only`
e identificou-se o relatório novo com `git ls-files --others --exclude-standard -- <arquivo>`.
O conteúdo completo desse arquivo foi lido com `Get-Content -Raw -Encoding UTF8`.
A função, o contrato e os comentários entraram juntos no commit de código,
com a validação preliminar executada antes dele.

Antes desta consolidação, `git diff --check fa7e1c5..HEAD` retornou código 0,
`git status --short --branch` mostrou árvore limpa, e `git ls-remote --heads origin main`
confirmou o mesmo HEAD local `c841cb419182b9d65ca567e6541d922c9a829a37`.
Todos os oito pushes da tabela retornaram código 0 após seus respectivos
commits. O hash desta consolidação e seu push são registrados na mensagem
de encerramento para evitar autorreferência.

Na mesma revisão, um comando Python pela `.venv` extraiu e reexecutou o
trecho do Anexo A, com os mesmos resultados. A verificação por AST confirmou
quatro laços aninhados e ausência de chamadas às rotinas proibidas
inspecionadas. Os links locais dos cinco documentos foram conferidos.
Também se confrontaram os sete SHA-256 do inventário do Relatório 01 com os
arquivos locais e todos coincidiram. `git check-ignore -v` listou as regras
aplicadas aos sete caminhos e `git ls-files data docs/references outputs`
listou somente os marcadores `.gitkeep`.

## 8. Preparação para a apresentação

| Pergunta | Resposta para a defesa |
|---|---|
| O que é correlação bidimensional? | Para cada pixel, alinha-se uma posição da máscara à coordenada do pixel e calcula-se a soma dos produtos entre pesos e valores da janela correspondente. |
| Em que ela difere da convolução? | A correlação usa os pesos na orientação fornecida. Na convolução, os deslocamentos têm sinal oposto, o que equivale a refletir máscara e âncora para aplicar a mesma regra de correlação. |
| Por que usar zero padding e o que acontece na borda? | A especificação adota zero para as posições externas. Perto da margem, alguns termos têm pixel zero e a resposta pode mudar em relação a uma janela totalmente interna. |
| Por que a saída mantém as dimensões? | A extensão permite ler uma janela inteira para cada coordenada original. Os laços externos atribuem um valor a cada par de índices da imagem. |
| Como a máscara é posicionada quando seu tamanho é par? | Cada eixo usa divisão inteira por dois como índice base zero. Uma máscara 2×2 tem âncora (1,1) e uma margem de zero acima e à esquerda. |
| O que fazem os quatro laços? | Dois selecionam uma linha e uma coluna de saída. Os outros dois visitam os pesos da máscara, somam o produto correspondente e gravam o acumulador na posição selecionada. |
| Por que a máscara conserva sua orientação? | A operação pedida é o produto interno da máscara dada com a vizinhança em cada deslocamento. Os índices do peso percorrem a ordem crescente de linhas e colunas. |
| Por que converter para float64 antes do produto? | Isso evita aritmética modular de inteiros de faixa reduzida e preserva respostas fracionárias e negativas dentro da precisão disponível. |
| Qual é o custo? | São $H W$ pixels de saída e $mn$ produtos por pixel. O tempo cresce como $HWmn$, e a maior alocação é a imagem estendida. |
| Por que usar laços em vez de um filtro pronto? | O Requisito 1 pede a implementação matemática no espaço. Os laços deixam explícitos o deslocamento, o comportamento na margem e a soma de produtos. |
| Como a função será usada em filtros espaciais? | Os filtros fornecerão suas máscaras de suavização e de derivada. Em Sobel, a orientação e o sinal de cada máscara precisam ser coerentes com a interpretação do gradiente. Os pesos que somam 1 de uma suavização são definidos no filtro. |

Para ensaiar, refazer as duas contas de canto e o último pixel da máscara
assimétrica sem executar Python. Em seguida, explicar o índice
`P[i + u, j + v]`, a relação com `I_0`, o efeito da âncora par, a influência
da escala dos coeficientes e a diferença entre erro de arredondamento e overflow.
Por último, relacionar o produto interno 1D dos slides à soma dupla.

## Anexo A — Comando reproduzível das verificações preliminares

Executado a partir da raiz do repositório. As três configurações de codificação
deixam legíveis os nomes de argumentos das mensagens no console Windows.

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$OutputEncoding = [Text.UTF8Encoding]::new($false)
$env:PYTHONIOENCODING='utf-8'
@'
import numpy as np
from src.correlation import correlate2d

base = np.array([[1, 2], [3, 4]])
retangular = np.array([[1.5, -2, 0.5], [3, 0.25, -1]])
casos = [
    ("identidade 1x1", base, [[1]], [[1, 2], [3, 4]]),
    ("identidade 3x3", base, [[0, 0, 0], [0, 1, 0], [0, 0, 0]], [[1, 2], [3, 4]]),
    ("zeros 2x2", base, [[0, 0], [0, 0]], [[0, 0], [0, 0]]),
    ("bordas 3x3", base, [[1, 1, 1], [1, 1, 1], [1, 1, 1]], [[10, 10], [10, 10]]),
    ("assimetrica 2x2", base, [[1, 2], [3, 4]], [[4, 11], [14, 30]]),
    ("retangular 2x3", retangular, [[0.5, -1, 2], [-2, 0.25, 1.5]],
     [[-2.625, -2.75, 4.125], [-4.375, -3.6875, -2.25]]),
    ("uint8", np.array([[255]], dtype=np.uint8), np.array([[255]], dtype=np.uint8), [[65025]]),
    ("decimal 0.1 x 0.2", [[0.1]], [[0.2]], [[0.02]]),
]
print(f"NumPy {np.__version__}")
for nome, imagem, mascara, esperado in casos:
    imagem, mascara = np.asarray(imagem), np.asarray(mascara)
    copia_imagem, copia_mascara = imagem.copy(), mascara.copy()
    imagem.setflags(write=False)
    mascara.setflags(write=False)
    obtido = correlate2d(imagem, mascara)
    assert obtido.shape == imagem.shape and obtido.dtype == np.float64
    assert not np.shares_memory(obtido, imagem) and not np.shares_memory(obtido, mascara)
    np.testing.assert_array_equal(imagem, copia_imagem)
    np.testing.assert_array_equal(mascara, copia_mascara)
    if nome == "decimal 0.1 x 0.2":
        np.testing.assert_allclose(obtido, esperado, rtol=1e-12, atol=1e-12)
    else:
        np.testing.assert_array_equal(obtido, esperado)
    print(f"{nome}: {obtido.tolist()} {obtido.shape} {obtido.dtype}; entradas preservadas")

assert correlate2d([[2]], [[3]]).tolist() == [[6.0]]
np.testing.assert_array_equal(correlate2d([[True]], [[False]]), [[0.0]])
print("listas 2D: [[6.0]]; booleanos: [[0.0]]")

invalidos = [
    ("imagem vazia", np.empty((0, 2)), [[1]], ValueError, "A imagem"),
    ("mascara vazia", base, np.empty((2, 0)), ValueError, "A máscara"),
    ("imagem 1D", [1, 2], [[1]], ValueError, "A imagem"),
    ("imagem com 3 canais", np.zeros((2, 2, 3)), [[1]], ValueError, "A imagem"),
    ("mascara irregular", base, [[1, 2], [3]], ValueError, "A máscara"),
    ("NaN", [[np.nan]], [[1]], ValueError, "A imagem"),
    ("infinito", base, [[np.inf]], ValueError, "A máscara"),
    ("texto", [["1"]], [[1]], TypeError, "A imagem"),
    ("complexo", base, [[1 + 2j]], TypeError, "A máscara"),
    ("overflow no produto", [[1e308]], [[2]], OverflowError, "float64"),
    ("overflow na soma", [[1e308, 1e308]], [[1, 1]], OverflowError, "float64"),
]
for nome, imagem, mascara, tipo, mensagem in invalidos:
    try:
        correlate2d(imagem, mascara)
    except tipo as erro:
        assert mensagem in str(erro)
        print(f"{nome}: {type(erro).__name__}: {erro}")
    else:
        raise AssertionError(f"Faltou erro para {nome}")
'@ | .\.venv\Scripts\python.exe -
exit $LASTEXITCODE
```
