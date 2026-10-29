import React from 'react';

import {readWorkspace, saveWorkspace} from './workspace';

const modes = ['system', 'light', 'dark'];

function applyTheme(mode) {
  if (mode === 'system') document.documentElement.removeAttribute('data-theme');
  else document.documentElement.setAttribute('data-theme', mode);
}

class ThemeToggle extends React.Component {
  constructor(props) {
    super(props);
    const saved = readWorkspace('theme', 'system');
    this.state = {mode: modes.includes(saved) ? saved : 'system'};
    applyTheme(this.state.mode);
  }

  onClick = () => {
    const mode = modes[(modes.indexOf(this.state.mode) + 1) % modes.length];
    saveWorkspace('theme', mode);
    applyTheme(mode);
    this.setState({mode});
  }

  render() {
    return <button type="button" className="theme-toggle" onClick={this.onClick}>Theme: {this.state.mode}</button>;
  }
}

export default ThemeToggle;
