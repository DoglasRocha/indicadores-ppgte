import type {
  DatasetState,
  DefesaRow,
  DiscenteRow,
  DocenteRow,
  InscricaoRow
} from '../types';

export function buildDemoDatasets(): DatasetState {
  const now = new Date().toISOString();

  const cities: Array<[string, string]> = [
    ['Curitiba', 'Paraná'],
    ['Curitiba', 'Paraná'],
    ['Curitiba', 'Paraná'],
    ['São José dos Pinhais', 'Paraná'],
    ['Ponta Grossa', 'Paraná'],
    ['Londrina', 'Paraná'],
    ['Maringá', 'Paraná'],
    ['Colombo', 'Paraná'],
    ['Joinville', 'Santa Catarina'],
    ['Florianópolis', 'Santa Catarina'],
    ['São Paulo', 'São Paulo'],
    ['Porto Alegre', 'Rio Grande do Sul'],
    ['Manaus', 'Amazonas'],
    ['Belo Horizonte', 'Minas Gerais']
  ];

  const rendas = [
    'Até um salário mínimo',
    'De um a dois salários mínimos',
    'De três a quatro salários mínimos',
    'De cinco a dez salários mínimos',
    'De onze a quinze salários mínimos'
  ];

  const graduacoes = [
    'Universidade pública federal',
    'Universidade pública municipal/estadual',
    'Universidade particular',
    'Outros'
  ];

  const conheceu = [
    'Internet',
    'Por informações de alunos ou ex-alunos da UTFPR',
    'Por informações de professores da UTFPR',
    'Por informações de familiares ou amigos',
    'Mediante outras fontes'
  ];

  const trabalho = ['Sim', 'Não', 'Não sabe'];

  const inscricoes: InscricaoRow[] = [];
  const discentes: DiscenteRow[] = [];

  let cpfCounter = 10000000100;
  const anos = [2021, 2022, 2023, 2024, 2025];

  anos.forEach((ano, yearIdx) => {
    const numCandidatos = 36 + yearIdx * 4;
    for (let i = 0; i < numCandidatos; i++) {
      cpfCounter++;
      const cpf = String(cpfCounter);
      const isMestrado = i % 3 !== 0;
      const curso = isMestrado ? '[246] PPGTE-MESTRADO' : '[247] PPGTE-DOUTORADO';

      // Tendência realista de ampliação da diversidade ao longo dos anos
      const rendaIdx =
        i % 10 < 3 + Math.min(yearIdx, 2)
          ? i % 2
          : 2 + (i % (rendas.length - 2));

      const gradIdx = i % 7 === 0 ? 3 : i % 5 < 2 ? 0 : i % 5 === 2 ? 1 : 2;

      inscricoes.push({
        curso,
        ano,
        cpf,
        como_conheceu: conheceu[(i + yearIdx) % conheceu.length],
        graduacao_obtida_em: graduacoes[gradIdx],
        renda_mensal_familiar: rendas[rendaIdx],
        tera_necessidade_de_trabalhar: trabalho[(i + yearIdx) % trabalho.length],
        campus: 'CT'
      });

      // Cerca de metade dos inscritos se torna discente matriculado
      if (i % 2 === 0) {
        const [cidade, estado] = cities[(i + yearIdx * 3) % cities.length];
        const isFemale = i % 10 < 5 + (yearIdx >= 2 ? 1 : 0);
        discentes.push({
          CPF: cpf,
          Sexo: isFemale ? 'F' : 'M',
          'Local Nascimento': i % 17 === 0 ? null : cidade,
          'Estado Nascimento': i % 17 === 0 ? null : estado,
          Curso: isMestrado ? 'Ppgte- (Mestrado Acadêmico)' : 'Ppgte- (Doutorado Acadêmico)',
          Matricula: 'Regular'
        });
      }
    }
  });

  const docentes: DocenteRow[] = [
    { Docente: 'Andrea Maila Voss Kominek', Gênero: 'F', 'Ano entrada': 2021 },
    { Docente: 'Cláudia Nociolini Rebechi', Gênero: 'F', 'Ano entrada': 2021 },
    { Docente: 'Marília Abrahão Amaral', Gênero: 'F', 'Ano entrada': 2021 },
    { Docente: 'Valdir Fernandes', Gênero: 'M', 'Ano entrada': 2021 },
    { Docente: 'Francis Kanashiro Meneghetti', Gênero: 'M', 'Ano entrada': 2021 },
    { Docente: 'Joao Carlos Pereira De Moraes', Gênero: 'M', 'Ano entrada': 2022 },
    { Docente: 'Marines Ribeiro Dos Santos', Gênero: 'F', 'Ano entrada': 2022 },
    { Docente: 'Alex Calazans', Gênero: 'M', 'Ano entrada': 2023 },
    { Docente: 'Ana Claudia Camila Veiga de França', Gênero: 'F', 'Ano entrada': 2023 },
    { Docente: 'Cintia de Souza Batista Tortato', Gênero: 'F', 'Ano entrada': 2024 },
    { Docente: 'Docente Convidada PPGTE', Gênero: 'F', 'Ano entrada': 2025 }
  ];

  const defesas: DefesaRow[] = [];
  for (let i = 0; i < 120; i++) {
    let banca: string;
    if (i % 10 < 2) {
      banca = 'Profa. Dra. Maria Silva, Profa. Dra. Ana Costa, Profa. Dra. Carla Lima';
    } else if (i % 10 < 9) {
      banca = 'Profa. Dra. Maria Silva, Prof. Dr. João Souza, Profa. Dra. Ana Costa';
    } else {
      banca = 'Prof. Dr. João Souza, Prof. Dr. Carlos Mendes, Prof. Dr. Pedro Alves';
    }
    defesas.push({
      id_defesa: `demo-${i + 1}`,
      nivel: i % 3 === 0 ? 'Doutorado/Qualificação' : 'Mestrado',
      participantes_banca: banca
    });
  }

  return {
    inscricoes: {
      key: 'inscricoes',
      fileName: 'demonstracao_inscricoes_ppgte.csv',
      loadedAt: now,
      isDemo: true,
      rows: inscricoes,
      validation: {
        valid: true,
        foundHeaders: [
          'Curso',
          'Ano',
          'CPF',
          'Como teve conhecimento do Curso/Programa desta instituição?',
          'Graduação obtida em:',
          'Renda total mensal de sua família se situa na faixa de:',
          'Você terá necessidade de trabalhar durante o curso?',
          'Campus'
        ],
        missingHeaders: [],
        extraHeaders: [],
        totalRows: inscricoes.length,
        filteredRows: inscricoes.length,
        warnings: [],
        errors: []
      }
    },
    discentes: {
      key: 'discentes',
      fileName: 'demonstracao_corpo_discente_ppgte.xlsx',
      loadedAt: now,
      isDemo: true,
      rows: discentes,
      validation: {
        valid: true,
        foundHeaders: ['CPF', 'Sexo', 'Local Nascimento', 'Estado Nascimento', 'Curso', 'Matricula'],
        missingHeaders: [],
        extraHeaders: [],
        totalRows: discentes.length,
        filteredRows: discentes.length,
        warnings: [],
        errors: []
      }
    },
    docentes: {
      key: 'docentes',
      fileName: 'demonstracao_docentes_ppgte.csv',
      loadedAt: now,
      isDemo: true,
      rows: docentes,
      validation: {
        valid: true,
        foundHeaders: ['Docente', 'Gênero', 'Ano entrada'],
        missingHeaders: [],
        extraHeaders: [],
        totalRows: docentes.length,
        filteredRows: docentes.length,
        warnings: [],
        errors: []
      }
    },
    defesas: {
      key: 'defesas',
      fileName: 'demonstracao_defesas_com_banca.csv',
      loadedAt: now,
      isDemo: true,
      rows: defesas,
      validation: {
        valid: true,
        foundHeaders: ['id_defesa', 'nivel', 'participantes_banca'],
        missingHeaders: [],
        extraHeaders: [],
        totalRows: defesas.length,
        filteredRows: defesas.length,
        warnings: [],
        errors: []
      }
    }
  };
}
