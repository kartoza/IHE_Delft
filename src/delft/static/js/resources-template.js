(function () {
  if (window.DelftResourcesTemplate) {
    window.DelftResourcesTemplate.initAll();
    return;
  }

  var MISSING_THUMBNAIL = '/static/geonode/img/missing_thumb.png';

  var RESOURCE_ICONS = {
    dataset: 'database',
    map: 'map',
    document: 'file',
    geostory: 'book',
    dashboard: 'dashboard'
  };

  function escapeHtml(value) {
    var div = document.createElement('div');
    div.textContent = value == null ? '' : String(value);
    return div.innerHTML.replace(/"/g, '&quot;');
  }

  function stripHtml(html) {
    var div = document.createElement('div');
    div.innerHTML = html || '';
    return div.textContent || '';
  }

  function groupHref(name) {
    return '/groups/group/' + encodeURIComponent(name) + '/';
  }

  /** Card HTML, same markup as the cards of the GeoNode 5.1 catalogue. */
  function cardTemplate(card) {
    return `
      <li>
        <div class="ms-resource-card ms-resource-card-type-grid ms-main-colors ms-flex-box _flex _flex-column _relative _interactive">
          <a class="_absolute _fill" href="${card.detailHref}"></a>
          <div class="ms-resource-card-body ms-flex-box _flex _flex-column ms-flex-fill">
            <img class="ms-resource-card-img ms-image-colors" src="${card.thumbnail}">
            <div class="ms-flex-box _flex _flex-column _flex-gap-sm _padding-sm ms-flex-fill">
              <div class="ms-resource-card-body-header ms-flex-box _flex _flex-gap-sm _flex-center-v">
                <div class="ms-flex-box _flex ms-flex-fill">
                  <div class="ms-text _font-size-md _ellipsis"><i class="fa fa-${card.icon}"></i> ${card.title}</div>
                </div>
              </div>
              ${card.abstract ? `<div class="ms-text _font-size-sm ms-resource-card-abstract">${card.abstract}</div>` : ''}
              <div class="ms-text _font-size-sm ms-resource-card-row ms-resource-card-row-origin">
                ${card.avatar ? `<img class="ms-resource-icon-logo" src="${card.avatar}" alt="">` : ''}
                <a href="${card.ownerHref}">${card.username}</a>
                ${card.groupName ? `from <a href="${card.groupHref}">${card.groupName}</a>` : ''}
                ${card.collaborators ? `with ${card.collaborators}` : ''}
              </div>
            </div>
          </div>
        </div>
      </li>`;
  }

  function renderCard(resource) {
    var owner = resource.owner || {};
    var group = resource.group || {};
    var groupName = group.title || (group.group_profile && group.group_profile.title) || group.name;
    var collaboratorGroups = resource.collaborator_groups || [];

    return cardTemplate({
      detailHref: escapeHtml(resource.detail_url || ''),
      icon: RESOURCE_ICONS[resource.resource_type] || 'file',
      thumbnail: escapeHtml(resource.thumbnail_url || MISSING_THUMBNAIL),
      title: escapeHtml(resource.title),
      abstract: escapeHtml(resource.raw_abstract || stripHtml(resource.abstract)),
      avatar: owner.avatar ? escapeHtml(owner.avatar) : '',
      username: escapeHtml(owner.username),
      ownerHref: escapeHtml('/people/profile/' + encodeURIComponent(owner.username || '') + '/'),
      groupName: groupName ? escapeHtml(groupName) : '',
      groupHref: group.name ? escapeHtml(groupHref(group.name)) : '',
      collaborators: collaboratorGroups.map(function (collaborator) {
        return '<a href="' + escapeHtml(groupHref(collaborator.name)) + '">' +
          escapeHtml(collaborator.title || collaborator.name) + '</a>';
      }).join(', ')
    });
  }

  function pageButtonTemplate(url, icon) {
    return url
      ? `<li><a href="" target="_self" data-url="${escapeHtml(url)}"><strong><i class="fa fa-${icon}"></i></strong></a></li>`
      : `<li class="disabled"><a href="" target="_self"><strong><i class="fa fa-${icon}"></i></strong></a></li>`;
  }

  /** Same markup as the members pagination (search/_pagination.html). */
  function renderPagination(data) {
    var links = data.links || {};
    if (!links.next && !links.previous) {
      return '';
    }
    return `
      <nav>
        <ul class="pagination pull-right">
          ${pageButtonTemplate(links.previous, 'angle-left')}
          <li><a href="" target="_self">page <span>${data.page}</span> of <span>${Math.ceil(data.total / data.page_size)}</span></a></li>
          ${pageButtonTemplate(links.next, 'angle-right')}
        </ul>
      </nav>`;
  }

  function load(container, url) {
    var list = container.querySelector('.gn-resources-embed-list');
    var status = container.querySelector('.gn-resources-embed-status');
    var pagination = container.querySelector('.gn-resources-embed-pagination');
    var loading = container.querySelector('.gn-resources-embed-loading');

    loading.style.display = 'flex';
    fetch(url, { credentials: 'same-origin', headers: { Accept: 'application/json' } })
      .then(function (response) {
        if (!response.ok) {
          throw new Error(response.status);
        }
        return response.json();
      })
      .then(function (data) {
        var resources = data.resources || [];
        list.innerHTML = resources.map(renderCard).join('');
        status.textContent = resources.length ? '' : 'No resources found.';
        pagination.innerHTML = renderPagination(data);
      })
      .catch(function () {
        list.innerHTML = '';
        pagination.innerHTML = '';
        status.textContent = 'Failed to load resources.';
      })
      .finally(function () {
        loading.style.display = 'none';
      });
  }

  /** When element opened. */
  function onFirstVisible(element, callback) {
    if (!('IntersectionObserver' in window)) {
      callback();
      return;
    }
    var observer = new IntersectionObserver(function (entries) {
      if (entries.some(function (entry) { return entry.isIntersecting; })) {
        observer.disconnect();
        callback();
      }
    });
    observer.observe(element);
  }

  function init(container) {
    if (container.getAttribute('data-initialised')) {
      return;
    }
    container.setAttribute('data-initialised', 'true');
    container.addEventListener('click', function (event) {
      var pageLink = event.target.closest('.gn-resources-embed-pagination a');
      if (!pageLink) {
        return;
      }
      event.preventDefault();
      if (pageLink.hasAttribute('data-url')) {
        load(container, pageLink.getAttribute('data-url'));
      }
    });
    onFirstVisible(container, function () {
      load(container, container.getAttribute('data-url'));
    });
  }

  function initAll() {
    document.querySelectorAll('.gn-resources-embed[data-url]').forEach(init);
  }

  window.DelftResourcesTemplate = { initAll: initAll };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initAll);
  } else {
    initAll();
  }
})();
