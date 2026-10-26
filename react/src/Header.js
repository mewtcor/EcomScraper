import React, { Component } from 'react';

import $ from 'jquery';

import {Fancy} from 'fancygrid-react';
import {readWorkspace, saveWorkspace} from './workspace';

class Header extends React.Component {
  constructor(props) {
    super(props);
  }

  componentDidMount() {
    this.restoreTab = () => {
      if (this.restoredTab || !Fancy.$) return;
      const ids = ['configuration-form-1', 'configuration-form-2', 'configuration-form-3',
        'configuration-links', 'configuration-products', 'configuration-varients', 'data-products', 'data-form-1'];
      if (ids.some(id => !Fancy.getWidget(id) || !Fancy.getWidget(id).onWindowResize)) return;
      const saved = readWorkspace('activeTab', 0);
      const tab = [0, 1, 2].includes(saved) ? saved : 0;
      this.restoredTab = true;
      document.querySelector('.header-list a[index="' + tab + '"]').click();
    };
    window.addEventListener('scraper-workspace-ready', this.restoreTab);
  }

  componentWillUnmount() {
    window.removeEventListener('scraper-workspace-ready', this.restoreTab);
  }

  render() {
      return (
        <header className="header">
		  <div className="header-first-child">
		    <div className="header-brand">
			  <span className="brand-mark" aria-hidden="true">E</span>
              <span>ecomscraper</span>
			</div>
            <nav aria-label="Main navigation">
			<ul className="header-list">
              <li><a index={0} onClick={this.onClick} className="active" href="#"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg><span>Runs</span></a></li>
              <li><a index={1} onClick={this.onClick} href="#"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><path d="M4 7h16M4 17h16"/><circle cx="9" cy="7" r="2" fill="#142131"/><circle cx="15" cy="17" r="2" fill="#142131"/></svg><span>Configuration</span></a></li>
              <li><a index={2} onClick={this.onClick} href="#"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/></svg><span>Data</span></a></li>
            </ul>
            </nav>
		  </div>
		</header>
      );
  }
  
  onClick(e) {
	e.preventDefault();
	$('.header-list .active').removeClass('active');
	var target = $(e.currentTarget),
	  index = parseInt(target.attr('index'));
	saveWorkspace('activeTab', index);
	
	target.addClass('active');
	$('#crumb').text(target.text().toUpperCase());
	
	$('.body .active').removeClass('active');
	
	switch(index){
	  case 0:
	    $('.body-runs').addClass('active');
	    break;
	  case 1:
		$('.body-configuration').addClass('active');
		if (!Fancy.$) break;
		var form1 = Fancy.getWidget('configuration-form-1'),
		  form2 = Fancy.getWidget('configuration-form-2'),
		  form3 = Fancy.getWidget('configuration-form-3'),
		  configurationLinksGrid = Fancy.getWidget('configuration-links'),
		  configurationProductsGrid = Fancy.getWidget('configuration-products'),
		  configurationVarientsGrid = Fancy.getWidget('configuration-varients'),
		  configurationImagesGrid = Fancy.getWidget('configuration-images'),
		  iframe = Fancy.get('iframe');
		
		form1.onWindowResize();
		form2.onWindowResize();
		form3.onWindowResize();
		configurationLinksGrid.onWindowResize();
		configurationProductsGrid.onWindowResize();
		configurationVarientsGrid.onWindowResize();
		
		iframe.css('width', $('.body-configuration').width() - 4);
	    break;
	  case 2:
	    $('.body-data').addClass('active');
		if (!Fancy.$) break;
		var dataProductsGrid = Fancy.getWidget('data-products'),
		  form = Fancy.getWidget('data-form-1');
		
		dataProductsGrid.onWindowResize();
		form.onWindowResize();
	    break;
	}
  }
}

export default Header;
