/* Pinnacle Find: a very small inverted index. Each term lists [page, weight]. */
(function () {
  var pages = [
    ["../new/#dimensions", "Acquisition of Remaining Dimensions"],
    ["../new/#zero", "Zero Declared a Strategic Asset"],
    ["../new/#ruling", "Ruling Reached"],
    ["../new/#lookup", "Response Times Improve Again"],
    ["../new/#weather", "Regarding the Lights"],
    ["../only/#index", "The Index"],
    ["../only/#weights", "Pinnacle Weights & Measures"],
    ["../only/#expansion", "Expansion Services"],
    ["../only/#facility", "Facility 9"],
    ["../corp/", "About the Company"],
    ["../contact/", "Contact Us"],
    ["../try/", "Try Pinnacle"]
  ];
  var index = {
    dimension: [[0, 2.9], [9, 1.1]], acquisition: [[0, 2.4]], merger: [[0, 1.6]],
    zero: [[1, 3.1], [0, 0.8]], nothing: [[1, 1.7], [9, 1.2]], sparse: [[1, 1.4], [9, 2.2]],
    law: [[2, 2.0]], court: [[2, 2.3]], ruling: [[2, 3.0]], government: [[2, 1.2], [8, 1.5]],
    fast: [[3, 1.9]], speed: [[3, 2.2]], answer: [[3, 2.1], [7, 0.6]], question: [[3, 1.3], [10, 1.4]],
    light: [[4, 2.8], [10, 0.7]], sky: [[4, 2.6]], prism: [[4, 1.8], [9, 1.5]], weather: [[4, 1.9], [9, 0.9]],
    index: [[5, 3.2]], search: [[5, 2.1], [3, 0.9]], find: [[5, 1.8]], retrieval: [[5, 2.5]],
    list: [[5, 1.6]], document: [[5, 1.4]], weight: [[6, 3.0]], term: [[6, 2.0], [7, 0.8]],
    learn: [[6, 1.4]], neural: [[6, 1.2], [7, 1.2]], expansion: [[7, 3.1]], word: [[7, 1.9]],
    mean: [[7, 1.5]], facility: [[8, 3.3]], job: [[9, 1.3], [8, 0.9]], company: [[9, 2.0]],
    pinnacle: [[9, 1.5], [11, 0.7]], who: [[9, 0.9]], help: [[10, 2.2]], contact: [[10, 3.0]],
    email: [[10, 1.7]], phone: [[10, 1.7]], download: [[11, 2.5]], access: [[11, 2.4]],
    free: [[11, 1.6]], cancel: [[11, 2.7]], install: [[11, 2.1]]
  };

  function lookup(word) {
    var stem = word.replace(/s$/, "");
    if (index.hasOwnProperty(word)) { return index[word]; }
    return index.hasOwnProperty(stem) ? index[stem] : [];
  }

  function search(text) {
    var words = text.toLowerCase().match(/[a-z0-9]+/g) || [];
    var scores = {}, used = 0;
    words.forEach(function (word) {
      var postings = lookup(word);
      if (postings.length) { used += 1; }
      postings.forEach(function (posting) {
        scores[posting[0]] = (scores[posting[0]] || 0) + posting[1];
      });
    });
    var ranked = Object.keys(scores).sort(function (a, b) { return scores[b] - scores[a]; });
    return { ranked: ranked, scores: scores, used: used };
  }

  function addLine(parent, text, tag) {
    var line = document.createElement(tag || "p");
    line.appendChild(document.createTextNode(text));
    parent.appendChild(line);
    return line;
  }

  document.getElementById("find").onsubmit = function () {
    var found = search(document.getElementById("query").value);
    var results = document.getElementById("results");
    results.innerHTML = "";
    if (!found.ranked.length) {
      addLine(results, "Nothing was found. We have a great deal of it.");
      return false;
    }
    addLine(results, "Dimensions consulted: " + found.used + " of 30,522. The rest were not necessary.");
    var list = addLine(results, "", "ol");
    found.ranked.forEach(function (id) {
      var item = addLine(list, "", "li"), link = addLine(item, pages[id][1], "a");
      link.href = pages[id][0];
      item.appendChild(document.createTextNode(" (" + found.scores[id].toFixed(1) + ")"));
    });
    return false;
  };
})();
