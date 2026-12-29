import { siBlender, siPython, siReddit, siThreedotjs } from 'simple-icons';

export const repository = 'https://github.com/hold-my-keyboard/public-demos';

export const studies = [
  {
    slug: 'captain',
    title: 'The Captain',
    category: 'Character art',
    introduction: 'How close can a real-time 3D character get to a single portrait? This rebuild starts with the captain on the left and extends the uniform all the way to her boots.',
    tools: [siPython, siBlender, siThreedotjs],
    board: './studies/captain/board.png',
    source: 'Nomos Asteron · Capitaine humaine',
    post: {
      label: 'r/aigamedev',
      author: 'u/not_so_french',
      icon: siReddit,
      url: 'https://www.reddit.com/r/aigamedev/comments/1yw1yz4/astra_image_generation_to_blender_am_i_doing_this/'
    },
    boardAlt: 'Nomos Asteron reference board with the captain’s portrait beside two Unity character studies',
    model: './studies/captain/captain.glb',
    shot: './studies/captain/captain.json',
    poster: './studies/captain/portrait.webp',
    crop: { x: 44, y: 143, size: 512, width: 1664, height: 832 },
    steps: [
      ['Fit the portrait', 'The eyes, mouth, nose and ear anchor an orthographic camera. Python reshapes the jaw, cheeks and brow of a MakeHuman base mesh in headless Blender.'],
      ['Build the hair', 'Curved guides sweep from the hairline into a coiled bun. Tapered ribbons form the fine strands, flyaways and loose curls.'],
      ['Tailor the uniform', 'Cross sections define the tunic, collar and sleeves. The red chevrons, seams and shoulder plates follow those surfaces. The unseen gloves, trousers and boots are an interpretation.'],
      ['Light the model', 'The skin uses a texture baked from the portrait. A second projection preserves photographed detail on visible surfaces near the source angle. Rotate to see the reconstruction, or turn off projection in the viewer.']
    ]
  }
];
