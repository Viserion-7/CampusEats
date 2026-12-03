document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-instant-search]").forEach(function (input) {
        const targetSelector = input.dataset.target;
        const target = document.querySelector(targetSelector);

        if (!target) return;

        const items = target.querySelectorAll("[data-search-item]");
        const emptyMessage = document.querySelector(
            input.dataset.emptyMessage || ""
        );

        function filterItems() {
            const query = input.value.trim().toLowerCase();
            let visibleCount = 0;

            items.forEach(function (item) {
                const searchableText = item.textContent.toLowerCase();
                const matches = searchableText.includes(query);

                item.hidden = !matches;

                if (matches) visibleCount++;
            });

            if (emptyMessage) {
                emptyMessage.hidden = visibleCount !== 0;
            }
        }

        input.addEventListener("input", filterItems);
        filterItems();
    });
    // Preserve menu scroll position after Add to Cart
    const savedScroll = sessionStorage.getItem("menuScrollPosition");

    if (savedScroll !== null) {
        window.scrollTo(0, parseInt(savedScroll, 10));
        sessionStorage.removeItem("menuScrollPosition");
    }

    document.querySelectorAll(".add-cart-form").forEach(function (form) {
        form.addEventListener("submit", function () {
            sessionStorage.setItem(
                "menuScrollPosition",
                window.scrollY
            );
        });
    });
});