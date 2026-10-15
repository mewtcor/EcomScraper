import {Fancy} from 'fancygrid-react';

import './Scrapper.css';
Fancy.MODULESDIR = '/ui-static/modules/';
Fancy.stylesLoaded = true;

Fancy.defineTheme('scrapper', {
  config: {
    panelBorderWidth: 0,    
    gridBorders: [0,0,1,0],
    gridWithoutPanelBorders: [1,1,1,1],
    panelBodyBorders: [0,0,0,0],
    charWidth: 7
  }
});
