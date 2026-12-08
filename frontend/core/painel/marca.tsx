'use client';

import Box from '@mui/material/Box';
import Image from 'next/image';

import { MARCA_CLARA, MARCA_ESCURA } from '@/core/marca';

/** As duas versões da logo vão no HTML; o esquema de cor ativo escolhe qual aparece. */
export function MarcaPainel({
  altura,
  preload = false,
}: {
  altura: number;
  preload?: boolean;
}) {
  return (
    <>
      <Box
        sx={[
          { display: 'flex' },
          (t) => t.applyStyles('dark', { display: 'none' }),
        ]}
      >
        <Image
          src={MARCA_CLARA}
          alt="MTPrev"
          preload={preload}
          style={{ height: altura, width: 'auto' }}
        />
      </Box>
      <Box
        sx={[
          { display: 'none' },
          (t) => t.applyStyles('dark', { display: 'flex' }),
        ]}
      >
        <Image
          src={MARCA_ESCURA}
          alt="MTPrev"
          style={{ height: altura, width: 'auto' }}
        />
      </Box>
    </>
  );
}
