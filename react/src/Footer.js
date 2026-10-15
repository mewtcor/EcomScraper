import React, { Component } from 'react';

class Footer extends React.Component {
  constructor(props) {
    super(props);
  }

  render() {
      return (
        <div className="footer">
		  <div className="footer-company">
			ecomscraper
		  </div>
          <span>Your scraping workspace</span>
		</div>
      );
  }
}

export default Footer;
