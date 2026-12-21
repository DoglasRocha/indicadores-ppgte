# Scraper e Cruzamento Fuzzy: Projetos de Extensão & Docentes PPGTE

Este repositório contém uma solução completa para:
1. **Extrair** todos os projetos de extensão do catálogo online da UTFPR Curitiba hospedado no Heyzine:
   `https://heyzine.com/flip-book/a3f8893821.html#page/63`
2. **Identificar** nome de projetos, coordenadores e vice-coordenadores.
3. **Cruzar** os coordenadores e vice-coordenadores com os docentes do PPGTE listados no arquivo `Docentes PPGTE - Página1 (1).csv` utilizando algoritmos de **Fuzzy String Matching** (Levenshtein ratio e Token Sort Ratio).

---

## 📁 Estrutura de Arquivos

- `scraper.py`: Faz a requisição da página do Heyzine, identifica o documento PDF gerador, faz o download e extrai o nome dos projetos, coordenadores, vice-coordenadores e áreas temáticas de cada página (páginas 8 a 63). Exporta para `projetos_extensao.csv` e `projetos_extensao.json`.
- `comparador_docentes.py`: Carrega os docentes do PPGTE e os dados extraídos pelo scraper, normaliza acentuações e caracteres especiais e aplica o matching fuzzy, gerando `docentes_projetos_extensao.csv` e `docentes_projetos_extensao.json`.
- `main.py`: Executa o pipeline de ponta a ponta.
- `projetos_extensao.csv` / `.json`: Dados extraídos do catálogo do Heyzine (56 projetos).
- `docentes_projetos_extensao.csv` / `.json`: Resultado da comparação com os 42 docentes do PPGTE.

---

## 🚀 Como Executar

### 1. Criar ambiente virtual e instalar dependências
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install requests beautifulsoup4 rapidfuzz pypdf
```
*(Nota: O sistema também aproveita o `pdftotext` do poppler-utils para extração direta de alta precisão)*

### 2. Executar o fluxo completo
```bash
python main.py
```

Ou executar os scripts individualmente:
```bash
# Apenas o scraper
python scraper.py

# Apenas a comparação fuzzy
python comparador_docentes.py
```

