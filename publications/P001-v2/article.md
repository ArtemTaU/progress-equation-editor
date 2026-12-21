# An Editorial AI Agent for Evidence-Based Publishing

How much work is left once the research is done? The editorial team still has to shape an argument, make the data legible, and write an announcement that stays within the evidence. An editorial service brings that work into one repeatable process, from the first outline to the files an author can publish.

[Workflow documentation](https://github.com/ArtemTaU/progress-equation-editor/blob/f1a3e309eca324628e8339dd1ff5dc26116bbbfe/README.md)

I made an editorial AI agent my first development priority. I wanted to publish faster while maintaining factual accuracy, editorial quality, and a consistent visual style.

## Plan the story before making the assets

The service starts with approved findings, sources, and any underlying data. For an article about software, the implementation, tests, and documentation can substantiate findings from development work. The brief defines the audience and central question and links the planned sections and figures to the results they explain. The author approves the brief before production, when it is still easy to narrow a claim or drop a chart that adds little.

[Planning instructions](https://github.com/ArtemTaU/progress-equation-editor/blob/a055bec4cb883ebe0252160f3aa595d21569929b/.agents/skills/article-architect/SKILL.md), [Editorial policy](https://github.com/ArtemTaU/progress-equation-editor/blob/a055bec4cb883ebe0252160f3aa595d21569929b/standards/editorial_policy.md)

![Workflow from approved research through planning, author approval, production, review, LinkedIn preparation, final author approval, and manual publication. Review sends editorial fixes back for revision and critical evidence gaps back to Research.](images/fig_01.png)

*Figure 1. The editorial workflow from approved research to manual publication.*

## Create once and export to several formats

The service generates an HTML reading copy from one editable Markdown draft. When the article needs a chart, one specification produces a PNG for the article, a scalable SVG, and an interactive HTML version that works offline. It also accepts standalone images with a figure number and title, as shown by the two diagrams in this article. The cover combines authorized artwork with approved title text, and the visuals carry alternative text. Shared inputs save the work of rebuilding each format by hand and give editors a common source when a value or label needs checking.

[Writing instructions](https://github.com/ArtemTaU/progress-equation-editor/blob/a055bec4cb883ebe0252160f3aa595d21569929b/.agents/skills/article-writer/SKILL.md), [Chart exports](https://github.com/ArtemTaU/progress-equation-editor/blob/f1a3e309eca324628e8339dd1ff5dc26116bbbfe/.agents/skills/chart-designer/SKILL.md), [Standalone images](https://github.com/ArtemTaU/progress-equation-editor/blob/a055bec4cb883ebe0252160f3aa595d21569929b/README.md#standalone-article-images), [Cover production](https://github.com/ArtemTaU/progress-equation-editor/blob/f1a3e309eca324628e8339dd1ff5dc26116bbbfe/.agents/skills/cover-designer/SKILL.md)

## Verify the claims and fix problems where they start

The reviewer checks the article against its sources, recalculates key figures, and inspects the final visuals and stated limitations. Suppose a benchmark falls from five minutes to three. That supports a 40% reduction on the tested workload. A statement about typical performance would need broader evidence. An inaccessible source blocks a pass. The report tells the editor where each problem appears and what to change. Critical evidence gaps go back to Research, and changes to reviewed content require a fresh review.

[Quality standard](https://github.com/ArtemTaU/progress-equation-editor/blob/f1a3e309eca324628e8339dd1ff5dc26116bbbfe/standards/quality_standard.md), [Review instructions](https://github.com/ArtemTaU/progress-equation-editor/blob/f1a3e309eca324628e8339dd1ff5dc26116bbbfe/.agents/skills/article-reviewer/SKILL.md)

## Prepare the launch from the reviewed article

After review, the service prepares a LinkedIn announcement, title options, search metadata, and hashtags. The launch copy follows the scope of the reviewed article, so a carefully qualified result keeps its meaning when condensed into a post. The service validates the package, and the author approves it and publishes it manually.

[Distribution policy](https://github.com/ArtemTaU/progress-equation-editor/blob/f1a3e309eca324628e8339dd1ff5dc26116bbbfe/standards/linkedin_policy.md), [Distribution instructions](https://github.com/ArtemTaU/progress-equation-editor/blob/f1a3e309eca324628e8339dd1ff5dc26116bbbfe/.agents/skills/linkedin-publisher/SKILL.md)

![The publication package groups the Markdown and HTML article, the cover and chart exports, and LinkedIn launch materials including an announcement, title options, search metadata, and hashtags.](images/fig_02.png)

*Figure 2. The article, visuals, and launch materials prepared for the author.*

For a team that publishes regularly, the practical test is whether it spends less time assembling files and making late corrections while making it easier to trace each major claim to evidence.
