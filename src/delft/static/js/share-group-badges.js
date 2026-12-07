/**
 * Share dialog: tag group rows with "Main group" or "Collaborator".
 *
 * The share dialog is rendered by the mapstore client, so the badges are
 * added to its DOM. Group rows show the group profile title, which is
 * matched with the resource's group and collaborator groups.
 */
(function () {
  var PANEL = '.gn-share-panel';
  var ROW_NAME = '.gn-share-permissions-list .gn-share-permissions-row .gn-share-permissions-name';
  var BADGE_CLASS = 'delft-share-badge';

  var currentPanel = null;
  var labels = null; // { title: label }

  function resourcePk() {
    var match = window.location.hash.match(/^#\/(?:detail\/)?[a-z]+\/(\d+)/);
    return match ? match[1] : null;
  }

  function groupTitle(group) {
    return group && ((group.group_profile && group.group_profile.title) || group.title || group.name);
  }

  function loadLabels(pk) {
    labels = null;
    return fetch('/api/v2/resources/' + pk, {credentials: 'same-origin'})
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (data) {
        var resource = data && data.resource;
        if (!resource) {
          return;
        }
        var result = {};
        (resource.collaborator_groups || []).forEach(function (group) {
          var title = groupTitle(group);
          if (title) {
            result[title] = 'Collaborator';
          }
        });
        var mainTitle = groupTitle(resource.group);
        if (mainTitle) {
          result[mainTitle] = 'Main group';
        }
        labels = result;
        render();
      })
      .catch(function (error) {
        console.error('[share badges]', error);
      });
  }

  function rowName(nameEl) {
    var text = '';
    nameEl.childNodes.forEach(function (node) {
      if (!(node.classList && node.classList.contains(BADGE_CLASS))) {
        text += node.textContent;
      }
    });
    return text.trim();
  }

  function render() {
    if (!currentPanel || !labels) {
      return;
    }
    currentPanel.querySelectorAll(ROW_NAME).forEach(function (nameEl) {
      var label = labels[rowName(nameEl)];
      var badge = nameEl.querySelector('.' + BADGE_CLASS);
      if (!label) {
        if (badge) {
          badge.remove();
        }
        return;
      }
      if (badge && badge.textContent === label) {
        return;
      }
      if (!badge) {
        badge = document.createElement('span');
        nameEl.appendChild(badge);
      }
      badge.className = BADGE_CLASS + ' ' + BADGE_CLASS + '-' +
        (label === 'Main group' ? 'main' : 'collaborator');
      badge.textContent = label;
    });
  }

  function check() {
    var panel = document.querySelector(PANEL);
    if (panel !== currentPanel) {
      currentPanel = panel;
      var pk = panel && resourcePk();
      if (pk) {
        // Load every time the dialog opens, so the labels are up to date.
        loadLabels(pk);
      } else {
        labels = null;
      }
      return;
    }
    render();
  }

  new MutationObserver(check).observe(document.body, {childList: true, subtree: true});
  check();
})();
