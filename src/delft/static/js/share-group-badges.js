/**
 * Share dialog: tag group rows with "Main group" or "Collaborator".
 *
 * The share dialog is rendered by the mapstore client, so the badges are
 * added to its DOM. Group rows show the group profile title, which is
 * matched with the resource's group and collaborator groups.
 */
(function () {
  var PERMISSIONS = '.ms-permissions';
  var ROW_NAME = '.ms-permissions-row .ms-permission-name';
  var BADGE_CLASS = 'delft-share-badge';
  var LABELS = {
    main: 'Main group',
    collaborator: 'Collaborator'
  };

  var currentPanel = null;
  var currentPk = null;
  var labels = null; // { title: 'main' | 'collaborator' }

  function resourcePk() {
    var hash = window.location.hash;
    var viewer = hash.match(/^#\/(?:detail\/)?[a-z]+\/(\d+)/);
    if (viewer) {
      return viewer[1];
    }
    var details = hash.match(/[?&]d=(\d+)/);
    return details ? details[1] : null;
  }

  function groupTitle(group) {
    return group && ((group.group_profile && group.group_profile.title) || group.title || group.name);
  }

  function loadLabels(pk) {
    labels = null;
    return fetch('/api/v2/resources/' + pk, { credentials: 'same-origin' })
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (data) {
        var resource = data && data.resource;
        if (!resource || pk !== currentPk) {
          return;
        }
        var result = {};
        (resource.collaborator_groups || []).forEach(function (group) {
          var title = groupTitle(group);
          if (title) {
            result[title] = 'collaborator';
          }
        });
        var mainTitle = groupTitle(resource.group);
        if (mainTitle) {
          result[mainTitle] = 'main';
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
      var type = labels[rowName(nameEl)];
      var badge = nameEl.querySelector('.' + BADGE_CLASS);
      if (!type) {
        if (badge) {
          badge.remove();
        }
        return;
      }
      if (badge && badge.textContent === LABELS[type]) {
        return;
      }
      if (!badge) {
        badge = document.createElement('span');
        nameEl.appendChild(badge);
      }
      badge.className = BADGE_CLASS + ' ' + BADGE_CLASS + '-' + type;
      badge.textContent = LABELS[type];
    });
  }

  function check() {
    var panel = document.querySelector(PERMISSIONS);
    var pk = panel ? resourcePk() : null;
    if (panel !== currentPanel || pk !== currentPk) {
      currentPanel = panel;
      currentPk = pk;
      labels = null;
      if (pk) {
        // Load every time the share tab opens, so the labels are up to date.
        loadLabels(pk);
      }
      return;
    }
    render();
  }

  new MutationObserver(check).observe(document.body, { childList: true, subtree: true });
  check();
})();
