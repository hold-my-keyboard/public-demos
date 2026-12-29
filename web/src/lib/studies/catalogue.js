export const repository = 'https://github.com/hold-my-keyboard/public-demos';

const entries = import.meta.glob('../../../../demos/*/content/study.json', { eager: true, import: 'default' });

export const studies = Object.entries(entries).map(([path, study]) => {
  const slug = path.split('/').at(-3);
  const assets = './studies/' + slug + '/';
  return {
    ...study, slug, assets,
    poster: assets + study.cover,
    board: study.board ? assets + study.board : undefined,
    id: String(study.number).padStart(3, '0')
  };
}).sort((a, b) => b.number - a.number);
