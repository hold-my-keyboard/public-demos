import { error } from '@sveltejs/kit';
import { studies } from '#lib/studies/catalogue.js';

export const entries = () => studies.map(({ slug }) => ({ demo: slug }));

export function load({ params }) {
  const study = studies.find(entry => entry.slug === params.demo);
  if (!study) error(404, 'Demo not found');
  return { study };
}
