import React from 'react';
import ReactDOM from 'react-dom';
import $ from 'jquery';
import './index.css';
import App from './App';
import 'fancygrid/client/fancy.min.css';

$.ajaxSetup({
  beforeSend(xhr, settings) {
    if (!/^(POST|PUT|PATCH|DELETE)$/i.test(settings.type) || settings.crossDomain) return;
    const token = document.cookie.split('; ').find(cookie => cookie.startsWith('_xsrf='));
    if (token) xhr.setRequestHeader('X-XSRFToken', decodeURIComponent(token.slice(6)));
  }
});

ReactDOM.render(<App />, document.getElementById('root'));
// Local administration should always use the current server build.
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.getRegistrations().then(items => items.forEach(item => item.unregister()));
}
