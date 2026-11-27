# Etapa 6 — Filtragem espacial dos traçados cardíacos

Introdução ao Processamento Digital de Imagens, UFPB, 2026.2. Professor Leonardo.
Sessão de 26/11/2026. A Etapa 6 aplica e avalia Gaussiano e Sobel nos três
traçados limpos da Figure1.png. Os resultados mantêm o alinhamento espacial,
a máscara binária e a régua original de cada painel.

## 1. Escopo, fontes e referência inicial

R08 rastreia o Requisito 2, item 3, da especificação oficial, p. 1. Ele exige
usar a correlação espacial do Requisito 1 para filtrar os traçados. Gaussiano
e Sobel são exemplos na especificação e ambos foram solicitados nesta etapa.
A descrição dos algoritmos e a produção de intermediários fornecem
evidências de R14 e R15, que também abrangem a entrega acadêmica.

| Material consultado | Aplicação |
|---|---|
| `Especificacao_do_Trabalho_Pratico.pdf`, pp. 1–2 | Requisitos oficiais de aplicação, operador próprio e documentação. |
| `PDI2026.2.pdf`, pp. 201–205 | Suavização, pesos com soma unitária, distribuição gaussiana bidimensional e exemplos. |
| `PDI2026.2.pdf`, pp. 223–230 | Normas do gradiente, matrizes Sobel, sinais nas vizinhanças e interpretação de bordas. |
| Relatórios das Etapas 1–5, requisitos e planos | Inventário, contrato de correlação, validação prévia, caixas das ROIs, máscara de traçado e réguas. |
| Intermediários locais de pré-processamento | Comparativo original/limpo, máscaras e metadados das ROIs. |

As páginas são físicas, numeradas a partir de 1. O texto foi extraído com
`pdftotext` e a especificação e os 13 slides foram conferidos em renderizações
do `pdftoppm`. Os avisos de fontes Symbol e ArialUnicode do Poppler motivaram
a conferência visual das fórmulas e matrizes nas páginas renderizadas.
A documentação das etapas anteriores registra a proveniência dos arquivos.
Os sete materiais do inventário local conferiram em tamanho e SHA-256.
A Figure1.png oficial tem 707 × 867 pixels, é RGB, ocupa 134.713 bytes e tem hash
`46fe30af0540d037fb0fb5266dce99c4dcdab4a5a9a74762a247bde34b82439b`.

A sessão começou com 91 commits e `main` local e remota em
`9ce63889708ae40c593b77ddbf8f63553f2fda3d`. O GitHub retornou `PRIVATE`.
A suíte de referência aprovou 103 testes em 0,95 s.

## 2. Fundamentos e exemplos manuais

### Correlação espacial do grupo

Com uma máscara de altura $m$ e largura $n$, a âncora tem linha
$a=\lfloor m/2\rfloor$ e coluna $b=\lfloor n/2\rfloor$. A imagem estendida
$I_0$ vale zero fora da ROI, e a função devolve um valor para cada pixel da ROI.

$$
R_h[i,j]=\sum_{u=0}^{m-1}\sum_{v=0}^{n-1} h[u,v]\, I_0[i+u-a,j+v-b].
$$

O requisito acadêmico vincula diretamente os filtros a esse cálculo de
vizinhança. Usar `src.correlation.correlate2d` aplica os mesmos laços de
multiplicação e soma já validados nas Etapas 2 e 3, com a mesma âncora, a
mesma ordem dos coeficientes, o mesmo zero padding e produtos e somas em
`float64`. Isso permite reproduzir uma resposta com uma janela e uma
máscara escritas no papel. A correlação entrega a soma de produtos. Uma
inversão dos coeficientes nos dois eixos deixaria a Gaussiana simétrica
igual, mas inverteria os sinais de Sobel.

### Gaussiana discreta

A distribuição gaussiana isotrópica centrada na origem, para deslocamentos
$(x,y)$ em pixels e desvio padrão $\sigma>0$, é

$$
G(x,y)=\frac{1}{2\pi\sigma^2}\exp\left(-\frac{x^2+y^2}{2\sigma^2}\right).
$$

Para construir uma máscara finita, amostram-se deslocamentos inteiros em
torno de sua âncora. Seja $w(x,y)=\exp(-(x^2+y^2)/(2\sigma^2))$ e $S$ a
soma dos pesos amostrados. O prefator $1/(2\pi\sigma^2)$ é comum a todos os
termos e cancela ao dividir pela soma discreta. Com $h=w/S$,
$\sum h=(\sum w)/S=1$, à precisão de ponto flutuante. A normalização pertence
à máscara. A correlação recebe os pesos definidos e aplica a fórmula da
seção anterior a todas as janelas, sem divisão por uma norma ou pelo suporte
válido. O tamanho delimita o suporte e o sigma controla a concentração
dos pesos dentro desse suporte.

Para $\sigma=1/\sqrt{2\ln 2}\approx0{,}8493$, os pesos ainda sem
normalização valem 1 no centro, 1/2 nos quatro vizinhos axiais e 1/4 nos
quatro cantos de uma máscara 3 × 3. A soma é 4. O resultado coincide com
o exemplo da p. 202.

```text
h = (1/16) × [[1, 2, 1],
              [2, 4, 2],
              [1, 2, 1]]
```

Em uma imagem constante de nível 16, um interior com suporte completo
responde 16. Ao centrar a janela sobre uma borda reta, os pesos válidos
perfazem 12/16 e a resposta vale 12. No canto, sobram 9/16 e a saída vale
9. Para um impulso unitário distante da margem, a saída tem os mesmos
pesos em torno do impulso por simetria.

### Sobel

Na imagem, $x$ cresce para a direita e $y$ para baixo. Usa-se a notação
$G_x$ para a derivada na direção horizontal e $G_y$ para a vertical. As
páginas 227–228 nomeiam as máscaras pela orientação da borda detectada.

```text
Sobel vertical, Hx       Sobel horizontal, Hy
  [-1, 0, 1]              [-1, -2, -1]
  [-2, 0, 2]              [ 0,  0,  0]
  [-1, 0, 1]              [ 1,  2,  1]
```

As máscaras combinam a diferença $[-1,0,1]$ no eixo de derivação e os
pesos $[1,2,1]$ no outro eixo. A soma nula rejeita uma constante no
interior. $G_x>0$ significa aumento para a direita e $G_y>0$ aumento para
baixo. Valores negativos indicam a transição inversa. Sem reescalonar os
pesos, uma rampa $I(x,y)=3x-4y$ produz $G_x=8\cdot 3=24$ e
$G_y=8\cdot(-4)=-32$ no interior. A magnitude vale
$\sqrt{24^2+(-32)^2}=40$.

$$
M=\sqrt{G_x^2+G_y^2},\qquad \theta=\operatorname{atan2}(G_y,G_x).
$$

`np.hypot` calcula a norma euclidiana. A p. 223 apresenta também a norma L1,
usada no exemplo da p. 229. Na vizinhança
`[[10,10,10],[0,10,10],[0,0,10]]`, obtém-se $(30,-30)$, com L1 de 60
e magnitude euclidiana de $30\sqrt 2$. Aqui a orientação é $-\pi/4$
em coordenadas da imagem, com positivos no sentido horário. O exemplo em
coordenadas cartesianas dos slides indica $+45^\circ$ para a direção
para cima e à direita. Quando $M=0$, a orientação é indefinida e fica
em `NaN`. Uma linha horizontal clara pode gerar dois extremos com sinais
opostos em $G_y$ e magnitude zero entre eles. Esses extremos localizam
transições nas bordas, e a linha original continua disponível na máscara.

## 3. Implementação e procedimento

`gaussian_kernel(size, sigma)` aceita um inteiro para máscara quadrada ou
uma tupla de dois inteiros para altura e largura. Cada dimensão deve ser
ímpar e positiva. Sigma precisa ser real, positivo e finito em `float64`.
A função escala os deslocamentos antes de elevá-los ao quadrado para
manter o peso central igual a 1 mesmo quando sigma é muito pequeno. Quando
os pesos distantes ficam abaixo da faixa representável, arredondam para
zero. Em sigma muito grande, os pesos tendem à distribuição uniforme na
janela fixa. `gaussian_filter` aplica os pesos em uma chamada à correlação.
`sobel_filter` aplica as duas máscaras `SOBEL_X` e `SOBEL_Y` em chamadas
separadas e retorna as quatro respostas `float64` em `SobelResult`. Ambas
as funções preservam a entrada e a forma $H\times W$.

```text
verificar o SHA-256 da Figure1 e abrir o RGB
segmentar os três painéis e obter a máscara limpa booleana de cada ROI
guardar a máscara original, as caixas e a régua RGB
aplicar correlate2d com Hx e Hy à máscara original
calcular magnitude e orientação a partir de Gx e Gy
para cada tamanho e sigma:
    amostrar a Gaussiana 2D e dividir pela soma dos pesos
    aplicar correlate2d à máscara original com esses pesos
    aplicar Sobel ao mapa gaussiano com duas chamadas à correlação
    comparar as respostas e a ocupação 2D em níveis fixos de diagnóstico
    guardar as respostas brutas, os tempos e as visualizações alinhadas
```

Os filtros recebem uma ROI inteira, com curva igual a 1 e fundo igual a 0.
Os recortes diagnósticos são feitos depois da filtragem. O filtro 3 × 3
usa um pixel de extensão em cada lado, o 5 × 5 usa dois e Sobel usa um.
No encadeamento, cada chamada estende por zeros a sua própria entrada.
O espaço de influência pode alcançar duas ou três linhas e colunas a
partir da borda da ROI, conforme a máscara Gaussiana. Uma diferença
calculada na margem pode refletir a fronteira com o exterior. A caixa
da plotagem permanece registrada dentro da ROI. O custo espacial direto
de uma aplicação é `O(HWmn)` e a forma de cada resposta continua a da ROI.

As alternativas previstas são Gaussiano 3 × 3 com sigma de 0,55 e 0,80 px,
5 × 5 com sigma de 0,80 e 1,10 px, Sobel direto e Sobel aplicado a cada saída
gaussiana. Usar sigma de 0,80 px nas duas dimensões permite comparar o efeito
do suporte mantendo o desvio padrão. O Gaussiano antes do Sobel permite
observar quanto a média atenua transições de alta frequência espacial.
