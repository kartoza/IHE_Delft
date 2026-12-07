(function () {
  if (window.DelftResourcesTemplate) {
    window.DelftResourcesTemplate.initAll();
    return;
  }

  var CATALOGUE_URL = '/catalogue/';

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

  function catalogueHref(hashPath) {
    return CATALOGUE_URL + '#' + hashPath;
  }

  function stripHtml(html) {
    var div = document.createElement('div');
    div.innerHTML = html || '';
    return div.textContent || '';
  }

  /** Card HTML. */
  function cardTemplate(card) {
    return `
      <li style="width: 334px; margin-right: 24px; margin-top: 24px;">
        <div class="gn-resource-card gn-card-type-undefined ">
          <a class="gn-resource-card-link" target="_self" href="${card.detailHref}"></a>
          <div class="card-resource-undefined">
            ${card.thumbnail
              ? `<img class="card-img-top" src="${card.thumbnail}">`
              : `<div class="card-img-top card-img-placeholder"><i class="fa fa-${card.icon}"></i></div>`}
            <div class="gn-resource-card-body-wrapper">
              <div class="card-body">
                <div class="card-title">
                  <div>
                    <a target="_self" href="${card.typeHref}"><i class="fa fa-${card.icon}"></i></a>
                    <a target="_self" href="${card.detailHref}" class="gn-card-title">${card.title}</a>
                  </div>
                </div>
                <p class="card-text gn-card-description">${card.abstract}</p>
              </div>
              <div class="gn-footer-wrapper">
                <div class="gn-card-footer" style="padding: 0px 0.5rem;">
                  <p class="card-text gn-card-user">
                    ${card.avatar ? `<img src="${card.avatar}" alt="${card.username}" class="gn-card-author-image">` : ''}
                    <a target="_self" href="${card.ownerHref}">${card.username}</a>
                    ${card.groupName ? `<span>from</span> <a href="${card.groupHref}">${card.groupName}</a>` : ''}
                    ${card.collaborators ? `<span style="margin-left: 3px;">with</span> ${card.collaborators}` : ''}
                  </p>
                </div>
                <div class="gn-card-actions">
                  <div class="gn-card-view-editor">
                    <a target="_self" href="${card.viewHref}" class="btn btn-primary"><span>View</span></a>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </li>`;
  }

  function renderCard(resource) {
    var type = resource.resource_type;
    var owner = resource.owner || {};
    var group = resource.group || {};
    var groupName = (group.group_profile && group.group_profile.title) || group.title || group.name;
    var collaboratorGroups = resource.collaborator_groups || [];

    return cardTemplate({
      detailHref: escapeHtml(catalogueHref('/detail/' + type + '/' + resource.pk)),
      typeHref: escapeHtml(catalogueHref('/search/?filter%7Bresource_type.in%7D=' + encodeURIComponent(type))),
      icon: RESOURCE_ICONS[type] || 'file',
      thumbnail: escapeHtml(resource.thumbnail_url || ''),
      title: escapeHtml(resource.title),
      abstract: escapeHtml(stripHtml(resource.abstract)),
      avatar: owner.avatar ? escapeHtml(owner.avatar) : '',
      username: escapeHtml(owner.username),
      ownerHref: escapeHtml(catalogueHref('/search/?filter%7Bowner.username.in%7D=' + encodeURIComponent(owner.username || ''))),
      groupName: groupName ? escapeHtml(groupName) : '',
      groupHref: group.name ? '/groups/group/' + encodeURIComponent(group.name) + '/' : '',
      collaborators: collaboratorGroups.map(function (collaborator) {
        return '<a href="/groups/group/' + encodeURIComponent(collaborator.name) + '/">' +
          escapeHtml(collaborator.title || collaborator.name) + '</a>';
      }).join(', '),
      viewHref: escapeHtml(resource.detail_url)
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
