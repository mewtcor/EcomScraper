import React from 'react';
import ReactDOM from 'react-dom';
import './index.css';
import App from './App';
import 'fancygrid/client/fancy.min.css';

ReactDOM.render(<App />, document.getElementById('root'));
// Local administration should always use the current server build.
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.getRegistrations().then(items => items.forEach(item => item.unregister()));
}
