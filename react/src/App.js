import React, { Component } from 'react';
import './App.css';

import Header from './Header';
import Body from './Body';
import Footer from './Footer';

import './theme/Scrapper';

import {Fancy} from 'fancygrid-react';
import ThemeToggle from './ThemeToggle';

Fancy.LICENSE = ['f3e1cd90dfb49ba1b9d16d7c5abe7260'];

class App extends Component {
  constructor(props) {
    super(props);
	
  }

  render() {
    return (
      <div className="shell">
        <Header></Header>
        <main className="main">
          <div className="topline"><span>Workspace / <strong id="crumb">Runs</strong></span><ThemeToggle /></div>
          <Body></Body>
          <Footer></Footer>
        </main>
      </div>
    );
  }
  
}

export default App;
