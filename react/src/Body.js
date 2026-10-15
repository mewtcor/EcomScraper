import React, { Component } from 'react';

import Runs from './body/Runs';
import Data from './body/Data';
import Configuration from './body/Configuration';

class Body extends React.Component {
  constructor(props) {
    super(props);
  }

  render() {
      return (
        <div className="body">
		  <Runs active={true}/>
		  <Configuration/>
		  <Data />
		</div>
      );
  }
}

export default Body;