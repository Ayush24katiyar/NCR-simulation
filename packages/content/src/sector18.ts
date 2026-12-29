/** Static Sector 18 / Atta Market content. Data only: no runtime game logic lives here. */

export const SLICE_TITLE = 'Sector 18 / Atta Market';

export type GigId = 'chai-stall-helper' | 'e-rickshaw-shuttle' | 'market-delivery';

export interface GigDef {
  id: GigId;
  title: string;
  summary: string;
  steps: readonly string[];
  rewardRupees: number;
}

export interface NpcLine {
  id: string;
  speaker: string;
  text: string;
}

export const SECTOR18_GIGS: readonly GigDef[] = [
  {
    id: 'chai-stall-helper',
    title: 'Chai stall helper',
    summary:
      'Mind the cutting chai stall outside the metro gate during the evening rush and keep the glasses coming.',
    steps: [
      'Pick up the order from the stall near the Sector 18 metro gate.',
      'Serve the waiting commuters before their glasses go cold.',
      'Carry the tray back without spilling more than one glass.',
    ],
    rewardRupees: 150,
  },
  {
    id: 'e-rickshaw-shuttle',
    title: 'E-rickshaw shuttle',
    summary:
      'Run a shared e-rickshaw loop between the metro station, Atta Market and the market gate.',
    steps: [
      'Pick up passengers at the Sector 18 metro stand.',
      'Follow the market loop and drop them at Atta Market.',
      'Return to the metro stand to finish the shift.',
    ],
    rewardRupees: 220,
  },
  {
    id: 'market-delivery',
    title: 'Atta Market delivery',
    summary:
      'Walk or drive a parcel of shop stock through the Atta Market lanes without losing it on the way.',
    steps: [
      'Collect the parcel from the shop in the market lane.',
      'Cross the crowded market lane to the customer near the market gate.',
      'Hand over the parcel and get the slip signed.',
    ],
    rewardRupees: 180,
  },
];

export const SECTOR18_NPC_LINES: readonly NpcLine[] = [
  {
    id: 'chai-wala-intro',
    speaker: 'Chai wala',
    text: 'Sector 18 mein chai ke bina din start nahi hota. Ek cutting chai, garam garam!',
  },
  {
    id: 'e-rickshaw-driver-intro',
    speaker: 'E-rickshaw driver',
    text: 'Metro se Atta Market tak ₹20. Baithiye, gaddi full ho rahi hai.',
  },
  {
    id: 'shopkeeper-intro',
    speaker: 'Shopkeeper',
    text: 'Atta Market mein sab kuch milta hai — bas galat gali mein mat ghoomna.',
  },
];
